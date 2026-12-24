"""공개된 벤치마크 코드로 Kaggle Sparkov의 모델 순위를 원본과 보정본에서 다시 구한다.

    python research/ranking.py prepare KAGGLE_DIR BENCHMARK_DIR
    python research/ranking.py tabular MODEL...
    python research/ranking.py lstm REGIME WORLD SEED...

BENCHMARK_DIR은 https://github.com/masenka31/fraud-benchmark 커밋 c547b7d다. 코드는 고치지 않고
부른다. PyTorch와 XGBoost가 따로 필요하다. 설계는 research/PROTOCOL.md를 따른다.
"""

import json
import sys
import time
from dataclasses import replace
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import pandas as pd
from worlds import FRAUD_DAYS, REPAIR, STUDY

OUT = STUDY / "ranking"
WORLDS = ("original", "repaired")
SEEDS = range(5)
SHARED = {}
# 카드의 지난 거래를 쓰지 않는 피처
NO_HISTORY = [
    *("hour", "minute", "weekday", "day", "month", "is_weekend", "hour_sin", "hour_cos"),
    *("amount", "amount_log1p", "amount_is_refund", "amount_cents", "amount_is_round_10"),
    *("amount_is_round_100", "amount_is_micro", "distance_from_home_km"),
    *("category", "job", "gender", "age_at_txn", "city_pop_log"),
]


def use_benchmark(folder: str | None = None) -> None:
    """저자의 코드를 불러올 수 있게 한다. prepare에서 받은 경로를 적어 두고 다시 쓴다."""
    note = OUT / "benchmark.txt"
    if folder:
        OUT.mkdir(parents=True, exist_ok=True)
        note.write_text(str(Path(folder).resolve()))
    sys.path.insert(0, str(Path(note.read_text()) / "src"))


def repair(df: pd.DataFrame) -> pd.DataFrame:
    """지워진 날을 채운다. 날짜는 unix_time으로 세고 배포된 시각 열의 연도 이동을 다시 입힌다."""
    import duckdb

    true_ts = pd.to_datetime(df["unix_time"], unit="s")
    shift = (df["event_time"] - true_ts).groupby(true_ts.dt.normalize()).agg(["min", "max"])
    if (shift["min"] != shift["max"]).any():
        raise RuntimeError("하루 안에서 시각 이동이 다릅니다")
    slim = pd.DataFrame(
        {
            "tx_id": df["trans_num"],
            "card_id": df["entity_id"].astype(str),
            "ts": true_ts,
            "is_fraud": df["is_fraud"].astype("int8"),
            "row": np.arange(len(df)),
        }
    )
    with duckdb.connect() as con:
        con.register("slim_rows", slim)
        con.execute("CREATE TABLE transactions AS SELECT * FROM slim_rows")
        con.execute(FRAUD_DAYS)
        con.execute(REPAIR)
        added = con.execute(
            "SELECT * FROM transactions WHERE tx_id LIKE '%-repaired-%' ORDER BY tx_id"
        ).df()
    rows = df.iloc[added["row"].to_numpy()].reset_index(drop=True)
    rows["trans_num"] = added["tx_id"].to_numpy()
    offset = shift["min"].reindex(added["ts"].dt.normalize()).to_numpy()
    rows["event_time"] = (added["ts"] + offset).to_numpy()
    both = pd.concat([df, rows], ignore_index=True)
    return both.sort_values("event_time", kind="stable", ignore_index=True)


def prepare(kaggle: str, benchmark: str) -> None:
    use_benchmark(benchmark)
    from fraud_benchmark.data.adapters.sparkov import SparkovAdapter
    from fraud_benchmark.data.campaigns import assign_campaigns
    from fraud_benchmark.data.delay import DelayParams, assign_reported_at
    from fraud_benchmark.experiments.features.sparkov import build
    from fraud_benchmark.experiments.features.util import write_features

    df = SparkovAdapter().to_canonical(Path(kaggle), {})
    df["event_time"] = df["event_time"].astype("datetime64[us]")
    # 저자의 configs/default.yaml에 있는 값
    delays = {
        "reported_at": DelayParams(7.0, 1.0, 0),
        "reported_at_slow": DelayParams(15.0, 1.665, 0, 365),
    }
    starts = df["event_time"].quantile(0.8), df["event_time"].quantile(0.9)
    for world, frame in (("original", df), ("repaired", repair(df))):
        frame["event_time"] = frame["event_time"].astype("datetime64[us]")
        frame["campaign_id"] = assign_campaigns(frame, pd.Timedelta("1D"))
        for column, params in delays.items():
            frame[column] = assign_reported_at(frame, params)
        t = frame["event_time"]
        frame["split"] = np.where(t < starts[0], "train", np.where(t < starts[1], "val", "test"))
        keys, features = build(frame)
        write_features(world, keys, features, features_dir=OUT, extra_keys=("reported_at_slow",))
        train = frame[frame["split"] == "train"]
        cutoff = train["event_time"].max()
        late = {c: int((train.loc[train["is_fraud"], c] > cutoff).sum()) for c in delays}
        counts = frame.groupby("split")["is_fraud"].agg(["size", "sum"]).to_dict()
        print(world, len(frame), counts, "train ends", cutoff, "late labels", late, flush=True)


def load() -> pd.DataFrame:
    """두 데이터를 이어 붙인다. 카드 이름에 데이터 이름을 붙여 이력이 섞이지 않게 한다."""
    parts = []
    for world in WORLDS:
        df = pd.read_parquet(OUT / f"{world}.parquet")
        df["world"] = world
        df["card"] = df["entity_id"].astype(str)
        df["entity_id"] = world + ":" + df["card"]
        parts.append(df)
    both = pd.concat(parts, ignore_index=True)
    for name in ("category", "job", "gender"):
        both[name] = both[name].astype("string").astype("category")
    return both


def save(name: str, df: pd.DataFrame, rows: dict, scores: dict, extra: dict) -> None:
    from sklearn.metrics import average_precision_score

    y = df["is_fraud"].to_numpy()
    arrays = {world: np.asarray(scores[world], dtype="float32") for world in rows}
    np.savez(OUT / f"{name}.npz", **arrays)
    ap = {w: [average_precision_score(y[rows[w]], s) for s in arrays[w]] for w in rows}
    (OUT / f"{name}.json").write_text(json.dumps({"ap": ap, **extra}, indent=1, default=float))
    print(name, {w: np.round(v, 4).tolist() for w, v in ap.items()}, flush=True)


def test_rows(df: pd.DataFrame) -> dict[str, np.ndarray]:
    test = (df["split"] == "test").to_numpy()
    return {w: np.flatnonzero(test & (df["world"] == w).to_numpy()) for w in WORLDS}


def tree_model(name: str, seed: int, weight: float):
    if name == "xgboost":
        from fraud_benchmark.experiments.models import XGB_PARAMS
        from xgboost import XGBClassifier

        return XGBClassifier(**XGB_PARAMS, scale_pos_weight=weight, random_state=seed)
    if name == "lightgbm":
        import lightgbm as lgb

        # 우리 모델의 설정에서 트리 수만 XGBoost와 맞춘다
        from fds.model import PARAMS

        settings = {**PARAMS, "n_estimators": 300, "learning_rate": 0.1, "random_state": seed}
        return lgb.LGBMClassifier(**settings)
    from sklearn.ensemble import RandomForestClassifier

    return RandomForestClassifier(
        100, min_samples_leaf=5, max_samples=0.25, n_jobs=4, random_state=seed
    )


def network(name: str, x: np.ndarray, codes: np.ndarray, sizes: list[int], y, train, seed: int):
    """저자의 LSTM과 같은 입력, 묶음 크기, 학습률, 에폭 수를 쓰는 MLP와 로지스틱 회귀."""
    import torch
    from torch import nn

    torch.manual_seed(seed)

    class Net(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            width = 1 if name == "logistic" else 8
            self.tables = nn.ModuleList(nn.Embedding(n, width) for n in sizes)
            inputs = x.shape[1] + width * len(sizes)
            hidden = [nn.Linear(inputs, 128), nn.ReLU(), nn.Dropout(0.2)]
            hidden += [nn.Linear(128, 64), nn.ReLU(), nn.Linear(64, 1)]
            self.head = nn.Linear(inputs, 1) if name == "logistic" else nn.Sequential(*hidden)

        def forward(self, ids):
            c = torch.from_numpy(codes[ids].astype("int64"))
            parts = [table(c[:, i]) for i, table in enumerate(self.tables)]
            return self.head(torch.cat([torch.from_numpy(x[ids]), *parts], dim=1)).squeeze(1)

    net = Net()
    weight = (~y[train]).sum() / y[train].sum()
    loss_of = nn.BCEWithLogitsLoss(pos_weight=torch.tensor(weight, dtype=torch.float32))
    optimizer = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=1e-4)
    rng = np.random.default_rng(seed)
    for _ in range(15):
        for ids in np.array_split(rng.permutation(train), len(train) // 1024 + 1):
            optimizer.zero_grad(set_to_none=True)
            loss = loss_of(net(ids), torch.from_numpy(y[ids].astype("float32")))
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            optimizer.step()
    net.eval()

    def predict(rows: np.ndarray) -> np.ndarray:
        with torch.inference_mode():
            return np.concatenate([net(p).numpy() for p in np.array_split(rows, 50)])

    return predict


def call(seed: int) -> list[np.ndarray]:
    import torch

    torch.set_num_threads(1)
    return SHARED["work"](seed)


def side_by_side(work, seeds) -> list[list[np.ndarray]]:
    """작은 신경망은 스레드를 늘리는 것보다 시드를 나란히 돌리는 편이 빠르다. 데이터는 나눠 쓴다."""
    SHARED["work"] = work
    with get_context("fork").Pool(4) as pool:
        return pool.map(call, seeds, chunksize=1)


def tabular(names: list[str]) -> None:
    use_benchmark()
    from fraud_benchmark.experiments.features.util import ARTIFACT_PREFIX, feature_columns
    from fraud_benchmark.experiments.lstm import encode_features

    df = load()
    y, rows = df["is_fraud"].to_numpy(bool), test_rows(df)
    everything = [
        c
        for c in feature_columns(df)
        if not c.startswith(ARTIFACT_PREFIX) and c not in ("world", "card")
    ]
    assert len(everything) == 46 and set(NO_HISTORY) <= set(everything)
    for source in WORLDS:
        mask = ((df["split"] == "train") & (df["world"] == source)).to_numpy()
        train = np.flatnonzero(mask)
        for features_name, features in (("full", everything), ("no_history", NO_HISTORY)):
            encoded = encode_features(df, features, mask)
            linear = np.column_stack([encoded.numeric, encoded.missing.astype("float32")])
            holes = np.where(encoded.missing, np.nan, encoded.numeric)
            trees = np.column_stack([holes, encoded.categorical]).astype("float32")
            for name in names:
                if (OUT / f"{name}-{features_name}-{source}.json").exists():
                    continue
                start = time.time()
                if name in ("mlp", "logistic"):
                    inputs = (linear, encoded.categorical, encoded.cardinalities, y, train)

                    def work(seed: int, name=name, inputs=inputs) -> list[np.ndarray]:
                        predict = network(name, *inputs, seed)
                        return [predict(rows[w]) for w in WORLDS]

                    found = side_by_side(work, SEEDS if name == "mlp" else [0])
                else:
                    weight = (~y[train]).sum() / y[train].sum()
                    found = []
                    for seed in SEEDS:
                        model = tree_model(name, seed, weight).fit(trees[train], y[train])
                        found.append([model.predict_proba(trees[rows[w]])[:, 1] for w in WORLDS])
                scores = {w: [part[i] for part in found] for i, w in enumerate(WORLDS)}
                extra = {"seconds": time.time() - start, "seeds": len(scores["original"])}
                save(f"{name}-{features_name}-{source}", df, rows, scores, extra)


def first_val(df: pd.DataFrame, source: str) -> pd.Timestamp:
    """학습이 끝난 바로 뒤의 시각."""
    end = df.loc[df["split"].eq("train") & df["world"].eq(source), "event_time"].max()
    return end + pd.Timedelta(microseconds=1)


def lstm(regime: str, source: str, seeds: list[int]) -> None:
    use_benchmark()
    from fraud_benchmark.experiments.lstm import LSTM_CONFIGS, train_and_predict
    from fraud_benchmark.experiments.sequence_experiment import prepare_sparkov

    df = load()
    rows = test_rows(df)
    split = df["split"].to_numpy(copy=True)
    # 학습 데이터만 train으로 남긴다. 쓰지 않는 행도 이름이 있어야 해서 val로 둔다
    split[(split == "train") & (df["world"] != source).to_numpy()] = "val"
    df["split"] = split
    ready = prepare_sparkov(regime, source=df.drop(columns=["world", "card"]), source_prepared=True)
    train = np.flatnonzero(split == "train")
    late = (
        df["split"].eq("val") & df["world"].eq(source) & df["event_time"].ge(first_val(df, source))
    )
    val = np.flatnonzero(late)
    config = replace(LSTM_CONFIGS["fixed15"], track_train_ap=False)

    def run(seed: int) -> None:
        import torch

        torch.set_num_threads(1)
        start = time.time()
        _, score, details = train_and_predict(
            ready.features,
            ready.positions_for,
            train,
            val,
            np.concatenate([rows[w] for w in WORLDS]),
            ready.y_fit,
            ready.y_true,
            seed,
            "cpu",
            config,
        )
        cuts = np.cumsum([len(rows[w]) for w in WORLDS])[:-1]
        parts = {w: [part] for w, part in zip(WORLDS, np.split(score, cuts), strict=True)}
        extra = {
            "seconds": time.time() - start,
            "visible_frauds": int(ready.y_fit[train].sum()),
            "history": details["history"],
        }
        save(f"lstm_{regime}-{seed}-{source}", df, rows, parts, extra)

    # 작은 모델이라 스레드를 늘리는 것보다 시드를 나란히 돌리는 편이 빠르다. 데이터는 나눠 쓴다
    todo = [s for s in seeds if not (OUT / f"lstm_{regime}-{s}-{source}.json").exists()]
    workers = [get_context("fork").Process(target=run, args=(seed,)) for seed in todo]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join()


if __name__ == "__main__":
    command, *rest = sys.argv[1:]
    if command == "prepare":
        prepare(*rest)
    elif command == "tabular":
        tabular(rest)
    else:
        lstm(rest[0], rest[1], [int(s) for s in rest[2:]])
