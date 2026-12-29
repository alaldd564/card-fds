import duckdb
import numpy as np
from sklearn.metrics import average_precision_score

from data import FEATURES, add_features, split
from train import fit

con = duckdb.connect("fds.duckdb", read_only=True)
kept_rows = con.execute("SELECT * FROM transactions").df()

day = kept_rows["card_id"] + kept_rows["ts"].dt.strftime("%Y-%m-%d")
fraud_days = set(day[kept_rows["is_fraud"] == 1])
erase = day.isin(fraud_days) & (kept_rows["is_fraud"] == 0)
erased_rows = kept_rows[~erase]
print(f"지운 정상 거래 {erase.sum():,}건")

def features(rows):
    memory = duckdb.connect()
    memory.register("transactions", rows)
    return add_features(memory)

kept, erased = features(kept_rows), features(erased_rows)
model = fit(erased)

def scored(df):
    test = split(df, "test")
    return test.assign(score=model.predict_proba(test[FEATURES])[:, 1])

def pr_auc(df):
    return average_precision_score(df["is_fraud"], df["score"])

exam_erased, exam_kept = scored(erased), scored(kept)
print(f"지워진 시험 {pr_auc(exam_erased):.3f}, 온전한 시험 {pr_auc(exam_kept):.3f}")

cards = np.sort(exam_kept["card_id"].unique())
groups_erased = dict(tuple(exam_erased.groupby("card_id")[["is_fraud", "score"]]))
groups_kept = dict(tuple(exam_kept.groupby("card_id")[["is_fraud", "score"]]))
rng = np.random.default_rng(42)

def pick(groups, names):
    return np.concatenate([groups[name].to_numpy() for name in names])

gaps = []
for _ in range(200):
    names = rng.choice(cards, len(cards))
    a, b = pick(groups_erased, names), pick(groups_kept, names)
    gaps.append(average_precision_score(a[:, 0], a[:, 1]) - average_precision_score(b[:, 0], b[:, 1]))
low, high = np.quantile(gaps, [0.025, 0.975])
print(f"차이의 95% 구간 {low:.3f} ~ {high:.3f}")
