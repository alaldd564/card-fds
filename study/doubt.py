import numpy as np
import pandas as pd

from data import FEATURES, split
from score import best_threshold, report
from train import fit

df = pd.read_parquet("features.parquet")
valid = split(df, "valid")

def check(name, data, features):
    score = fit(data, features).predict_proba(valid[features])[:, 1]
    report(name, valid["is_fraud"], score, best_threshold(valid["is_fraud"], score))

mixed = df.copy()
mixed["is_fraud"] = np.random.default_rng(42).permutation(mixed["is_fraud"])
check("정답을 섞음", mixed, FEATURES)

check("거래 정보만", df, ["amount", "hour", "weekday", "category"])

for name in ["category", "amount", "amount_sum_24h"]:
    check(f"{name} 뺌", df, [f for f in FEATURES if f != name])
