import json

import numpy as np
import pandas as pd

threshold = json.load(open("model.json"))["threshold"]
valid = pd.read_parquet("valid_scored.parquet")
test = pd.read_parquet("test_scored.parquet")

def psi(before, after):
    edges = np.unique(before.quantile(np.linspace(0, 1, 11)[1:-1]))
    size = len(edges) + 1
    a = np.bincount(np.searchsorted(edges, before, side="right"), minlength=size) / len(before) + 1e-4
    b = np.bincount(np.searchsorted(edges, after, side="right"), minlength=size) / len(after) + 1e-4
    return ((b - a) * np.log(b / a)).sum()

def precision_range(part, draws=2000):
    alarm = part["score"] >= threshold
    table = pd.DataFrame({"caught": alarm & (part["is_fraud"] == 1), "alarm": alarm})
    cards = table.groupby(part["card_id"]).sum().to_numpy()
    picks = np.random.default_rng(42).integers(0, len(cards), (draws, len(cards)))
    caught, alarms = cards[picks].sum(axis=1).T
    return np.quantile(caught / alarms, [0.025, 0.975])

for month, part in test.groupby(test["ts"].dt.month):
    low, high = precision_range(part)
    print(f"{month}월: 24시간 거래 수 PSI {psi(valid['tx_count_24h'], part['tx_count_24h']):.2f}, "
          f"정밀도 95% 구간 {low:.1%} ~ {high:.1%}")
