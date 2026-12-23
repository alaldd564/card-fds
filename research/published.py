"""Kaggle에 배포된 Sparkov 파일에서 규칙을 세고, 보정하면 점수가 얼마나 달라지는지 본다.

실행: PYTHONPATH=research python research/published.py DIR
DIR에는 fraudTrain.csv와 fraudTest.csv가 있어야 한다. 설계는 research/PROTOCOL.md를 따른다.
"""

import json
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from matrix import FAST, FEATURE_SETS, evaluate, filled, frauds_after_legit
from worlds import FRAUD_DAYS, REPAIR, audit

from fds.baselines import make_logistic
from fds.features import compute_features
from fds.metrics import best_threshold
from fds.model import train
from fds.paths import REPORTS

# unix_time의 실제 날짜. 시험은 fraudTest.csv의 시작과 같다
TRAIN_FROM, STOP_FROM, VALID_FROM = "2012-02-01", "2013-01-21", "2013-03-21"
WORLDS = ("removed", "repaired")
DRAWS = 1000

LOAD = """
    CREATE TABLE transactions AS
    SELECT
        trans_num                                AS tx_id,
        CAST(cc_num AS VARCHAR)                  AS card_id,
        make_timestamp({clock})                  AS ts,
        amt                                      AS amount,
        category,
        regexp_replace(merchant, '^fraud_', '')  AS merchant,
        lat                                      AS home_lat,
        long                                     AS home_long,
        merch_lat,
        merch_long,
        CAST(is_fraud AS TINYINT)                AS is_fraud
    FROM read_csv($files, union_by_name = true)
"""
CLOCKS = {
    "unix_time": "unix_time * 1000000",
    "trans_date_trans_time": "epoch_us(trans_date_trans_time)",
}


def load(folder: Path, clock: str) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    files = [str(folder / name) for name in ("fraudTrain.csv", "fraudTest.csv")]
    con.execute(LOAD.format(clock=CLOCKS[clock]), {"files": files})
    con.execute(FRAUD_DAYS)
    return con


def neighbours(con: duckdb.DuckDBPyConnection) -> dict:
    """사기가 난 날의 일주일 전, 사기가 없던 날에 정상 거래가 있던 비율."""
    days, active = con.execute("""
        WITH legit AS (
            SELECT DISTINCT card_id, CAST(ts AS DATE) AS day FROM transactions WHERE is_fraud = 0
        )
        SELECT count(*), count(l.day)
        FROM fraud_days f
        LEFT JOIN fraud_days busy ON busy.card_id = f.card_id AND busy.day = f.day - 7
        LEFT JOIN legit l ON l.card_id = f.card_id AND l.day = f.day - 7
        WHERE busy.day IS NULL
    """).fetchone()
    return {"days": days, "with_legit": active}


def fit(model_name: str, df: pd.DataFrame, features: list[str]):
    if model_name == "lightgbm":
        model = train(df, features, stop_from=STOP_FROM, **FAST)
        return lambda x: model.predict_proba(x[features])[:, 1]
    model = make_logistic()
    model.fit(filled(df, features), df["is_fraud"])
    return lambda x: model.predict_proba(filled(x, features))[:, 1]


class Ranked:
    """점수 순서로 한 번만 정렬해 두고, 거래 가중치를 바꿔 가며 PR-AUC를 구한다."""

    def __init__(self, y: np.ndarray, score: np.ndarray) -> None:
        self.order = np.argsort(-score, kind="stable")
        self.y, ranked = y[self.order], score[self.order]
        # 점수가 같은 거래는 한 묶음이므로 묶음 끝의 누적값을 쓴다
        self.end = np.append(np.flatnonzero(np.diff(ranked)), len(ranked) - 1)

    def pr_auc(self, weight: np.ndarray) -> float:
        weight = weight[self.order].astype(float)
        hit = np.cumsum(weight * self.y)[self.end]
        seen = np.cumsum(weight)[self.end]
        precision = np.divide(hit, seen, out=np.zeros_like(hit), where=seen > 0)
        return float((np.diff(hit, prepend=0) * precision).sum() / hit[-1])


def bootstrap(tests: dict[str, pd.DataFrame], scores: dict[str, np.ndarray]) -> dict:
    """카드를 다시 뽑아 두 시험의 PR-AUC 차이 구간을 구한다. 두 시험에 같은 카드를 쓴다."""
    cards = np.unique(np.concatenate([df["card_id"].unique() for df in tests.values()]))
    codes = {w: np.searchsorted(cards, df["card_id"].to_numpy()) for w, df in tests.items()}
    ranked = {w: Ranked(tests[w]["is_fraud"].to_numpy(), scores[w]) for w in WORLDS}
    rng = np.random.default_rng(0)
    gaps = []
    for _ in range(DRAWS):
        weight = np.bincount(rng.integers(len(cards), size=len(cards)), minlength=len(cards))
        ap = {w: ranked[w].pr_auc(weight[codes[w]]) for w in WORLDS}
        gaps.append(ap["removed"] - ap["repaired"])
    low, high = np.quantile(gaps, [0.025, 0.975])
    return {"low": low, "high": high}


def main(folder: Path) -> None:
    result = {"audit": {clock: audit(load(folder, clock)) for clock in CLOCKS}}
    con = load(folder, "unix_time")
    result["week_before"] = neighbours(con)
    test_from = con.execute(
        "SELECT make_timestamp(min(unix_time) * 1000000) FROM read_csv($file)",
        {"file": str(folder / "fraudTest.csv")},
    ).fetchone()[0]

    worlds = {"removed": compute_features(con)}
    con.execute(REPAIR)
    result["audit"]["repaired"] = audit(con)
    worlds["repaired"] = compute_features(con)
    print(json.dumps(result, default=int), flush=True)

    worlds = {w: df.sort_values(["ts", "tx_id"], ignore_index=True) for w, df in worlds.items()}
    mixed = frauds_after_legit(worlds["repaired"])
    tests = {w: df[df["ts"] >= test_from] for w, df in worlds.items()}
    rows = []
    for features_name, features in FEATURE_SETS.items():
        for model_name in ("logistic", "lightgbm"):
            for source, df in worlds.items():
                known = df[(df["ts"] >= TRAIN_FROM) & (df["ts"] < test_from)]
                predict = fit(model_name, known[known["ts"] < VALID_FROM], features)
                valid = known[known["ts"] >= VALID_FROM]
                threshold = best_threshold(valid["is_fraud"].to_numpy(), predict(valid))
                scores = {w: predict(test) for w, test in tests.items()}
                row = {"features": features_name, "model": model_name, "train": source}
                for w in WORLDS:
                    row[w] = evaluate(tests[w], scores[w], threshold, mixed)
                row["pr_auc_gap"] = {
                    "mean": row["removed"]["pr_auc"] - row["repaired"]["pr_auc"],
                    **bootstrap(tests, scores),
                }
                rows.append(row)
                key = "recall_after_legit_fpr_0.1pct"
                print(features_name, model_name, source, row["pr_auc_gap"], flush=True)
                print({w: (row[w]["pr_auc"], row[w][key]) for w in WORLDS}, flush=True)
    result["models"] = rows
    text = json.dumps(result, ensure_ascii=False, indent=1, default=float)
    (REPORTS / "study_kaggle.json").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
