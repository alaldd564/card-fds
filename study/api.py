import json
from datetime import datetime

import duckdb
import lightgbm as lgb
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from data import CATEGORIES, FEATURES, add_features

app = FastAPI()
model = lgb.Booster(model_file="model.txt")
threshold = json.load(open("model.json"))["threshold"]
NAMES = {
    "amount": "금액", "hour": "시간대", "weekday": "요일", "category": "업종",
    "amount_vs_card": "평소 금액과의 차이", "amount_vs_category": "같은 업종 평소 금액과의 차이",
    "tx_count_1h": "최근 1시간 거래 수", "tx_count_24h": "최근 24시간 거래 수",
    "amount_sum_24h": "최근 24시간 사용액", "minutes_since_prev": "직전 거래와의 간격",
}

class NewTransaction(BaseModel):
    card_id: str
    ts: datetime
    amount: float = Field(gt=0)
    category: str

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/score")
def score(new: NewTransaction):
    if new.category not in CATEGORIES:
        raise HTTPException(422, "모르는 업종이에요")
    ts = new.ts.replace(tzinfo=None)
    with duckdb.connect("fds.duckdb", read_only=True) as con:
        past = con.execute(
            "SELECT * FROM transactions WHERE card_id = ? AND ts < ?", [new.card_id, ts]
        ).df()
    if past.empty:
        raise HTTPException(404, "이력이 없는 카드예요")
    row = {"tx_id": "new", "card_id": new.card_id, "ts": ts,
           "amount": new.amount, "category": new.category, "is_fraud": 0}
    with duckdb.connect() as memory:
        memory.register("transactions", pd.concat([past, pd.DataFrame([row])]))
        features = add_features(memory)
    features = features[features["tx_id"] == "new"][FEATURES]
    value = float(model.predict(features)[0])
    parts = model.predict(features, pred_contrib=True)[0][:-1]
    top = sorted(zip(FEATURES, parts), key=lambda pair: -pair[1])[:3]
    return {"score": round(value, 4), "alert": value >= threshold,
            "reasons": [NAMES[name] for name, part in top if part > 0]}
