"""정상 거래를 일부만 지웠을 때 감사가 찾아내는지 잰다.

    PYTHONPATH=research python research/power.py audit    # reports/audit_power.json
    PYTHONPATH=research python research/power.py score    # 놓친 결함이 올리는 점수
설계는 research/PROTOCOL.md의 "감사 방법이 약한 결함도 찾는가"를 따른다.
"""

import json
import sys
from multiprocessing import get_context

import numpy as np
import pandas as pd
from audit import audit
from sklearn.metrics import average_precision_score
from worlds import STUDY, generate

from fds.paths import REPORTS

SEEDS = range(201, 211)
RATES = (0, 0.1, 0.25, 0.5, 0.75, 0.9, 1)
CARDS = (None, 100, 30, 10)
REPEATS = 5
SCORE_SEEDS = (201, 202, 203)
SCORE_RATES = (0, 0.25, 0.5, 0.75, 1)


def erase(df: pd.DataFrame, rate: float, rng: np.random.Generator) -> pd.DataFrame:
    """사기가 난 카드-일의 정상 거래를 확률 rate로 지운다."""
    key = df["card_id"].astype(str) + df["ts"].dt.strftime("%Y%m%d")
    on_fraud_day = key.isin(key[df["is_fraud"] == 1])
    gone = on_fraud_day & (df["is_fraud"] == 0) & (rng.random(len(df)) < rate)
    return df[~gone]


def audits(seed: int) -> list[dict]:
    columns = ["card_id", "ts", "is_fraud"]
    kept = pd.read_parquet(STUDY / f"features_{seed}_kept.parquet", columns=columns)
    cards = kept.loc[kept["is_fraud"] == 1, "card_id"].unique()
    kept = kept[kept["card_id"].isin(cards)]
    rng = np.random.default_rng(seed)
    rows = []
    for size in CARDS:
        for repeat in range(1 if size is None else REPEATS):
            chosen = cards if size is None else rng.choice(cards, size, replace=False)
            part = kept[kept["card_id"].isin(chosen)]
            for rate in RATES:
                df = erase(part, rate, rng)
                found = audit(df.rename(columns={"card_id": "entity", "is_fraud": "label"}))
                rows.append(
                    {
                        "seed": seed,
                        "cards": size or "all",
                        "repeat": repeat,
                        "rate": rate,
                        "days": found["compared_days"],
                        "verdict": found["verdict"],
                        **{k: found["before"][k] for k in ("ratio", "low", "high")},
                    }
                )
    return rows


def summarise(rows: list[dict]) -> list[dict]:
    df = pd.DataFrame(rows)
    df["erased"] = df["verdict"] == "지움"
    df["below_one"] = df["high"] < 1
    df["cards"] = df["cards"].astype(str)
    groups = df.groupby(["cards", "rate"], sort=False)
    table = groups.agg(
        audits=("rate", "size"),
        days=("days", "mean"),
        ratio=("ratio", "mean"),
        low=("low", "mean"),
        high=("high", "mean"),
        erased=("erased", "mean"),
        below_one=("below_one", "mean"),
    )
    return table.reset_index().to_dict("records")


def scores(seed: int) -> list[dict]:
    """rate만큼 지운 데이터로 학습해 같은 데이터와 지우지 않은 데이터에서 시험한다."""
    import duckdb
    from matrix import lightgbm, split

    from fds.features import FEATURES, compute_features
    from fds.load import load

    rng = np.random.default_rng(seed)
    worlds = {}
    with duckdb.connect() as con:
        load(con, generate(seed))
        raw = con.execute("SELECT * FROM transactions").df()
        for rate in SCORE_RATES:
            part = erase(raw, rate, rng)  # noqa: F841 (아래 SQL이 이름으로 읽는다)
            con.execute("CREATE OR REPLACE TABLE transactions AS SELECT * FROM part")
            worlds[rate] = compute_features(con).sort_values(["ts", "tx_id"], ignore_index=True)
    truth = split(worlds[0], "test")
    rows = []
    for rate, df in worlds.items():
        predict = lightgbm(split(df, "train"), FEATURES)
        own = split(df, "test")
        row = {"seed": seed, "rate": rate}
        for name, test in (("own", own), ("truth", truth)):
            row[name] = float(average_precision_score(test["is_fraud"], predict(test)))
        print(row, flush=True)
        rows.append(row)
    return rows


def write(name: str, value) -> None:
    path = REPORTS / "audit_power.json"
    result = json.loads(path.read_text()) if path.exists() else {}
    result[name] = value
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1] == "audit":
        with get_context("spawn").Pool(4) as pool:
            found = [row for rows in pool.map(audits, SEEDS, chunksize=1) for row in rows]
        write("audit", summarise(found))
    else:
        write("score", [row for seed in SCORE_SEEDS for row in scores(seed)])
