import json
from pathlib import Path

import lightgbm as lgb
import pandas as pd

from data import FEATURES, split
from score import report

if Path("final_done.txt").exists():
    raise SystemExit("시험은 이미 봤어요. 결과를 보고 모델을 고치면 안 돼요.")

model = lgb.Booster(model_file="model.txt")
threshold = json.load(open("model.json"))["threshold"]
test = split(pd.read_parquet("features.parquet"), "test")
test = test.assign(score=model.predict(test[FEATURES]))

report("테스트 전체", test["is_fraud"], test["score"], threshold)
for month, part in test.groupby(test["ts"].dt.month):
    report(f"{month}월", part["is_fraud"], part["score"], threshold)
test.to_parquet("test_scored.parquet")
Path("final_done.txt").write_text("done")
