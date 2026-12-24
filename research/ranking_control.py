"""보정한 시험이 정답을 대신할 수 있는지, 저자의 LSTM으로 생성기 데이터에서 확인한다.

    python research/ranking_control.py GENERATOR_SEED TRAIN_WORLD MODEL_SEED...
    python research/ranking_control.py summary    # reports/study_ranking_control.json

한 데이터로 학습한 LSTM을 원본 규칙, 규칙 없음(정답), 보정 데이터에서 시험한다.
ranking.py prepare를 먼저 실행해 둔다.
"""

import json
import sys

import numpy as np
import pandas as pd
import ranking
from worlds import STUDY, generate

from fds.paths import REPORTS

WORLDS = ("original", "kept", "repaired")
HOME = STUDY / "ranking"


def raw(seed: int) -> pd.DataFrame:
    files = sorted(generate(seed).glob("tx_*.csv"))
    df = pd.concat([pd.read_csv(file, sep="|") for file in files], ignore_index=True)
    df["event_time"] = pd.to_datetime(df["trans_date"] + " " + df["trans_time"])
    df["entity_id"] = df["cc_num"].astype("string")
    df["is_fraud"] = df["is_fraud"].astype(bool)
    return df.sort_values("event_time", kind="stable", ignore_index=True)


def erase(df: pd.DataFrame) -> pd.DataFrame:
    key = df["entity_id"].astype(str) + df["event_time"].dt.strftime("%Y%m%d")
    return df[df["is_fraud"] | ~key.isin(key[df["is_fraud"]])].reset_index(drop=True)


def prepare(seed: int) -> None:
    from fraud_benchmark.experiments.features.sparkov import build
    from fraud_benchmark.experiments.features.util import write_features

    kept = raw(seed)
    original = erase(kept)
    starts = [original["event_time"].quantile(q) for q in (0.8, 0.9)]
    for world, df in (
        ("original", original),
        ("kept", kept),
        ("repaired", ranking.repair(original)),
    ):
        df["event_time"] = df["event_time"].astype("datetime64[us]")
        df["reported_at"] = df["reported_at_slow"] = pd.Series(pd.NaT, index=df.index)
        t = df["event_time"]
        df["split"] = np.where(t < starts[0], "train", np.where(t < starts[1], "val", "test"))
        keys, features = build(df)
        folder = ranking.OUT
        write_features(world, keys, features, features_dir=folder, extra_keys=("reported_at_slow",))
        print(seed, world, len(df), int(df["is_fraud"].sum()), flush=True)


def load(source: str) -> pd.DataFrame:
    """학습할 데이터만 모두 읽고, 나머지는 시험 거래와 카드마다 그 앞의 거래 10건만 남긴다."""
    parts = []
    for world in WORLDS:
        df = pd.read_parquet(ranking.OUT / f"{world}.parquet")
        if world != source:
            test = df["split"] == "test"
            before = df[~test].groupby("entity_id", observed=True).tail(10).index
            df = df[test | df.index.isin(before)]
        df["world"], df["card"] = world, df["entity_id"].astype(str)
        df["entity_id"] = world + ":" + df["card"]
        parts.append(df)
    both = pd.concat(parts, ignore_index=True)
    for name in ("category", "job", "gender"):
        both[name] = both[name].astype("string").astype("category")
    return both


def summary() -> None:
    rows = []
    for path in sorted(HOME.glob("seed_*/lstm_off-*.json")):
        ap = {world: values[0] for world, values in json.loads(path.read_text())["ap"].items()}
        _, model_seed, source = path.stem.split("-")
        rows.append(
            {"data": path.parent.name, "train": source, "model_seed": int(model_seed), **ap}
        )
    text = json.dumps(rows, ensure_ascii=False, indent=1)
    (REPORTS / "study_ranking_control.json").write_text(text + "\n", encoding="utf-8")
    print(pd.DataFrame(rows).round(4).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "summary":
        summary()
    else:
        ranking.use_benchmark()
        ranking.OUT, ranking.WORLDS = HOME / f"seed_{sys.argv[1]}", WORLDS
        ranking.OUT.mkdir(exist_ok=True)
        if not (ranking.OUT / "repaired.parquet").exists():
            prepare(int(sys.argv[1]))
        note = HOME / "benchmark.txt"
        (ranking.OUT / note.name).write_text(note.read_text())
        ranking.load = lambda: load(sys.argv[2])
        ranking.lstm("off", sys.argv[2], [int(s) for s in sys.argv[3:]])
