"""최근 거래 횟수와 직전 거래까지의 시간만 보는 모델이 결함에서 얻는 점수를 잰다.

실행: PYTHONPATH=research python research/recency.py SEED...
      PYTHONPATH=research python research/recency.py kaggle DIR
      PYTHONPATH=research python research/recency.py summary
설계는 research/PROTOCOL.md의 "지움이 나온 데이터에서 추가로 할 일"을 따른다.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from matrix import lightgbm, split
from published import STOP_FROM, TRAIN_FROM, VALID_FROM, bootstrap, load
from scipy.stats import t
from sklearn.metrics import average_precision_score
from worlds import REPAIR, STUDY, WORLDS

from fds.features import compute_features
from fds.model import train
from fds.paths import REPORTS

RECENCY = ["tx_count_1h", "tx_count_24h", "minutes_since_prev"]
COLUMNS = ["tx_id", "ts", "is_fraud", *RECENCY]


def generated(seed: int) -> list[dict]:
    worlds = {
        w: pd.read_parquet(STUDY / f"features_{seed}_{w}.parquet", columns=COLUMNS) for w in WORLDS
    }
    rows = []
    for source in WORLDS:
        predict = lightgbm(split(worlds[source], "train"), RECENCY)
        for target in WORLDS:
            test = split(worlds[target], "test")
            score = average_precision_score(test["is_fraud"], predict(test))
            base = float(test["is_fraud"].mean())
            rows.append(
                {"seed": seed, "train": source, "test": target, "pr_auc": score, "base_rate": base}
            )
    return rows


def kaggle(folder: Path) -> list[dict]:
    con = load(folder, "unix_time")
    test_from = con.execute(
        "SELECT make_timestamp(min(unix_time) * 1000000) FROM read_csv($file)",
        {"file": str(folder / "fraudTest.csv")},
    ).fetchone()[0]
    worlds = {"removed": compute_features(con)}
    con.execute(REPAIR)
    worlds["repaired"] = compute_features(con)
    worlds = {w: df.sort_values(["ts", "tx_id"], ignore_index=True) for w, df in worlds.items()}
    tests = {w: df[df["ts"] >= test_from] for w, df in worlds.items()}
    rows = []
    for source, df in worlds.items():
        known = df[(df["ts"] >= TRAIN_FROM) & (df["ts"] < VALID_FROM)]
        model = train(known, RECENCY, stop_from=STOP_FROM, learning_rate=0.1, n_estimators=400)
        scores = {w: model.predict_proba(test[RECENCY])[:, 1] for w, test in tests.items()}
        ap = {w: average_precision_score(tests[w]["is_fraud"], scores[w]) for w in tests}
        gap = {"mean": ap["removed"] - ap["repaired"], **bootstrap(tests, scores)}
        rows.append({"train": source, **ap, "gap": gap})
    return rows


def interval(values: np.ndarray) -> dict:
    half = t.ppf(0.975, len(values) - 1) * values.std(ddof=1) / np.sqrt(len(values))
    mean = values.mean()
    return {"mean": mean, "low": mean - half, "high": mean + half, "n": len(values)}


def summary() -> dict:
    paths = sorted(STUDY.glob("recency_2*.json"))
    df = pd.DataFrame([row for path in paths for row in json.loads(path.read_text())])
    wide = df.pivot(index="seed", columns=["train", "test"], values="pr_auc")
    result = {
        "features": RECENCY,
        "base_rate": df.groupby("test")["base_rate"].mean().to_dict(),
        "generated": {
            source: {
                **{target: interval(wide[source][target].to_numpy()) for target in WORLDS},
                "gap": interval((wide[source]["removed"] - wide[source]["kept"]).to_numpy()),
            }
            for source in WORLDS
        },
        "kaggle": json.loads((STUDY / "recency_kaggle.json").read_text()),
    }
    text = json.dumps(result, ensure_ascii=False, indent=1, default=float)
    (REPORTS / "audit_recency.json").write_text(text + "\n", encoding="utf-8")
    return result


def save(name: str, rows: list[dict]) -> None:
    text = json.dumps(rows, indent=1, default=float)
    (STUDY / f"recency_{name}.json").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1] == "summary":
        print(json.dumps(summary(), indent=1, default=float))
    elif sys.argv[1] == "kaggle":
        save("kaggle", kaggle(Path(sys.argv[2])))
    else:
        for value in sys.argv[1:]:
            save(value, generated(int(value)))
            print(value, flush=True)
