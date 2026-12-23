"""거래 위험 점수 API."""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Annotated, Literal

import pandas as pd
from fastapi import FastAPI, HTTPException, Query, Request
from pydantic import AfterValidator, BaseModel, Field

from fds.explain import CATEGORY_NAMES
from fds.features import CATEGORIES
from fds.paths import ARTIFACTS
from fds.scoring import QUEUE_FROM, Scorer, UnknownCard

LATEST = datetime(2025, 12, 31, 23, 59, 59)


def _in_demo_period(value: datetime) -> datetime:
    if value.tzinfo is not None:
        raise ValueError("시간대 없이 보내 주세요")
    if not QUEUE_FROM.to_pydatetime() <= value <= LATEST:
        raise ValueError("2025-12-18부터 2025-12-31 사이여야 합니다")
    return value


class ScoreRequest(BaseModel):
    card_id: str = Field(examples=["C0005"])
    ts: Annotated[datetime, AfterValidator(_in_demo_period)] = Field(
        examples=["2025-12-30T23:40:00"]
    )
    amount: float = Field(gt=0, le=1_000_000, allow_inf_nan=False, examples=[980.5])
    category: Literal[tuple(CATEGORIES)] = Field(examples=["shopping_net"])
    merch_lat: float | None = Field(default=None, ge=-90, le=90)
    merch_long: float | None = Field(default=None, ge=-180, le=180)


class Reason(BaseModel):
    feature: str
    text: str
    contribution: float


class ScoreResponse(BaseModel):
    score: float
    threshold: float
    alert: bool
    reasons: list[Reason]


class TransactionSummary(BaseModel):
    tx_id: str
    card_id: str
    ts: datetime
    amount: float
    category: str
    category_name: str
    merchant: str
    score: float
    alert: bool


class TransactionPage(BaseModel):
    total: int
    items: list[TransactionSummary]


class HistoryItem(BaseModel):
    tx_id: str
    ts: datetime
    amount: float
    category_name: str
    merchant: str
    # 심사 기간 전의 거래는 점수를 매기지 않아 비어 있다
    alert: bool | None


class TransactionDetail(TransactionSummary):
    threshold: float
    reasons: list[Reason]
    history: list[HistoryItem]


class Validation(BaseModel):
    start: date
    end: date
    frauds: int
    caught: int
    alerts: int


class Meta(BaseModel):
    model_version: str
    threshold: float
    missed_fraud_cost: float
    false_alarm_cost: float
    validation: Validation
    total: int
    alerts: int
    cards: list[str]
    categories: dict[str, str]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.scorer = Scorer(Path(os.environ.get("FDS_ARTIFACTS", ARTIFACTS)))
    yield


app = FastAPI(title="카드 이상거래탐지 API", version="1.0.0", lifespan=lifespan)


def _summary(row: pd.Series) -> dict:
    return {
        "tx_id": row["tx_id"],
        "card_id": row["card_id"],
        "ts": row["ts"].to_pydatetime(),
        "amount": float(row["amount"]),
        "category": row["category"],
        "category_name": CATEGORY_NAMES[row["category"]],
        "merchant": row["merchant"],
        "score": float(row["score"]),
        "alert": bool(row["alert"]),
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/meta")
def meta(request: Request) -> Meta:
    scorer: Scorer = request.app.state.scorer
    valid = scorer.meta["valid"]
    start, end = map(date.fromisoformat, scorer.meta["splits"]["valid"])
    return Meta(
        model_version=scorer.meta["version"],
        threshold=scorer.threshold,
        missed_fraud_cost=scorer.meta["cost"]["missed_fraud"],
        false_alarm_cost=scorer.meta["cost"]["false_alarm"],
        validation=Validation(
            start=start,
            end=end - timedelta(days=1),
            frauds=valid["tp"] + valid["fn"],
            caught=valid["tp"],
            alerts=valid["tp"] + valid["fp"],
        ),
        total=len(scorer.queue),
        alerts=int(scorer.queue["alert"].sum()),
        cards=sorted(scorer.queue["card_id"].unique()),
        categories=CATEGORY_NAMES,
    )


@app.get("/transactions")
def transactions(
    request: Request,
    alert: bool | None = None,
    card_id: str | None = None,
    sort: Literal["recent", "score"] = "recent",
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TransactionPage:
    rows = request.app.state.scorer.queue
    if alert is not None:
        rows = rows[rows["alert"] == alert]
    if card_id:
        rows = rows[rows["card_id"] == card_id]
    if sort == "score":
        rows = rows.sort_values("score", ascending=False, kind="stable")
    page = rows.iloc[offset : offset + limit]
    return TransactionPage(total=len(rows), items=[_summary(r) for _, r in page.iterrows()])


@app.get("/transactions/{tx_id}")
def transaction(tx_id: str, request: Request) -> TransactionDetail:
    scorer: Scorer = request.app.state.scorer
    found = scorer.queue[scorer.queue["tx_id"] == tx_id]
    if found.empty:
        raise HTTPException(404, "거래를 찾을 수 없습니다")
    row = found.iloc[0]
    past = scorer.card_history(row["card_id"])
    # 피처가 비교하는 기간과 같은 최근 30일을 보여준다
    recent = past["ts"].between(row["ts"] - pd.Timedelta(days=30), row["ts"], inclusive="left")
    past = past[recent].iloc[::-1]
    history = [
        HistoryItem(
            tx_id=p["tx_id"],
            ts=p["ts"].to_pydatetime(),
            amount=float(p["amount"]),
            category_name=CATEGORY_NAMES[p["category"]],
            merchant=p["merchant"],
            alert=scorer.alerts.get(p["tx_id"]),
        )
        for _, p in past.iterrows()
    ]
    return TransactionDetail(
        **_summary(row),
        threshold=scorer.threshold,
        reasons=scorer.reasons(found),
        history=history,
    )


@app.post("/score")
def score(body: ScoreRequest, request: Request) -> ScoreResponse:
    """카드의 과거 거래와 함께 새 거래 한 건을 평가한다. 거래는 저장하지 않는다."""
    scorer: Scorer = request.app.state.scorer
    try:
        value, alert, reasons = scorer.score_new(
            body.card_id,
            pd.Timestamp(body.ts),
            body.amount,
            body.category,
            body.merch_lat,
            body.merch_long,
        )
    except UnknownCard as error:
        raise HTTPException(404, "데모 데이터에 없는 카드입니다") from error
    return ScoreResponse(score=value, threshold=scorer.threshold, alert=alert, reasons=reasons)
