"""저장된 모델로 거래에 점수를 매긴다. 피처는 학습 때와 같은 SQL로 계산한다."""

import json
from pathlib import Path

import duckdb
import lightgbm as lgb
import pandas as pd

from fds.explain import top_reasons
from fds.features import FEATURES, compute_features

# 이 날짜부터 화면에 보여준다. 그 앞은 피처 계산용 이력이다
QUEUE_FROM = pd.Timestamp("2025-12-18")


class UnknownCard(LookupError):
    pass


def _features(rows: pd.DataFrame) -> pd.DataFrame:
    with duckdb.connect() as con:
        con.register("rows", rows)
        # 라벨은 모르는 값이므로 비워 둔다
        con.execute("CREATE TABLE transactions AS SELECT *, NULL::TINYINT AS is_fraud FROM rows")
        return compute_features(con)


class Scorer:
    def __init__(self, artifacts: Path) -> None:
        self.meta = json.loads((artifacts / "model.json").read_text(encoding="utf-8"))
        self.threshold: float = self.meta["threshold"]
        self.booster = lgb.Booster(model_file=artifacts / "model.txt")
        with duckdb.connect() as con:
            self.history = con.execute(
                "SELECT * FROM read_parquet(?)", [str(artifacts / "demo.parquet")]
            ).df()
        features = _features(self.history)
        queue = features[features["ts"] >= QUEUE_FROM].copy()
        queue["score"] = self.booster.predict(queue[FEATURES])
        queue["alert"] = queue["score"] >= self.threshold
        queue["merchant"] = queue["tx_id"].map(self.history.set_index("tx_id")["merchant"])
        self.queue = queue.sort_values(["ts", "tx_id"], ascending=False).reset_index(drop=True)
        self.alerts = dict(zip(queue["tx_id"], queue["alert"].map(bool), strict=True))

    def reasons(self, features: pd.DataFrame) -> list[dict]:
        return top_reasons(self.booster, features)[0]

    def card_history(self, card_id: str) -> pd.DataFrame:
        rows = self.history[self.history["card_id"] == card_id]
        if rows.empty:
            raise UnknownCard(card_id)
        return rows

    def score_new(
        self,
        card_id: str,
        ts: pd.Timestamp,
        amount: float,
        category: str,
        merch_lat: float | None = None,
        merch_long: float | None = None,
    ) -> tuple[float, bool, list[dict]]:
        """새 거래 한 건을 카드의 과거 이력과 함께 평가한다. 거래는 저장하지 않는다."""
        past = self.card_history(card_id)
        past = past[past["ts"] < ts]
        home = self.card_history(card_id).iloc[0]
        new = {
            "tx_id": "new",
            "card_id": card_id,
            "ts": ts,
            "amount": amount,
            "category": category,
            "merchant": "",
            "home_lat": home["home_lat"],
            "home_long": home["home_long"],
            # 위치를 모르면 집 근처로 본다
            "merch_lat": home["home_lat"] if merch_lat is None else merch_lat,
            "merch_long": home["home_long"] if merch_long is None else merch_long,
        }
        rows = pd.concat([past, pd.DataFrame([new])], ignore_index=True)
        features = _features(rows)
        features = features[features["tx_id"] == "new"]
        score = float(self.booster.predict(features[FEATURES])[0])
        return score, score >= self.threshold, self.reasons(features)
