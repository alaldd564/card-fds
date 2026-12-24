"""정답을 아는 생성기 데이터에서 다섯 모델의 순위가 결함 때문에 달라지는지 본다.

    PYTHONPATH=research:src python research/models.py trees SEED...
    PYTHONPATH=research:src python research/models.py mlp SEED...
    PYTHONPATH=research:src python research/models.py summary    # reports/study_models.json
PyTorch와 XGBoost를 따로 설치해야 한다. 설계는 research/PROTOCOL.md의 B를 따른다.
"""

import json
import sys
from itertools import combinations

import numpy as np
import pandas as pd
from scipy.stats import t
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import average_precision_score
from worlds import STUDY, WORLDS

from fds.baselines import make_logistic
from fds.features import CATEGORIES, FEATURES, NUMERIC, SPLITS
from fds.model import PARAMS
from fds.paths import REPORTS

NO_HISTORY = ["amount", "hour", "weekday", "home_distance_km", "category"]
FEATURE_SETS = {"history": FEATURES, "no_history": NO_HISTORY}
MODELS = ("logistic", "random_forest", "xgboost", "lightgbm", "mlp")
# mlp는 스레드 하나로도 속도가 같아 트리 모델과 나란히 돌린다
GROUPS = {"trees": MODELS[:4], "mlp": MODELS[4:]}
THREADS = {"trees": 3, "mlp": 1}


def table(df: pd.DataFrame, features: list[str]) -> pd.DataFrame:
    """안 쓰는 피처는 상수로 두어 어느 모델에도 정보를 주지 않는다."""
    unused = [f for f in FEATURES if f not in features]
    return df[FEATURES].assign(**dict.fromkeys(unused, 0.0))


def trees(name: str, seed: int, weight: float):
    if name == "xgboost":
        from xgboost import XGBClassifier

        return XGBClassifier(
            n_estimators=300,
            max_depth=6,
            learning_rate=0.1,
            subsample=0.8,
            colsample_bytree=0.8,
            tree_method="hist",
            n_jobs=THREADS["trees"],
            scale_pos_weight=weight,
            random_state=seed,
        )
    if name == "lightgbm":
        import lightgbm as lgb

        settings = {**PARAMS, "n_estimators": 300, "learning_rate": 0.1, "random_state": seed}
        return lgb.LGBMClassifier(**{**settings, "n_jobs": THREADS["trees"]})
    return RandomForestClassifier(
        100, min_samples_leaf=5, max_samples=0.25, n_jobs=THREADS["trees"], random_state=seed
    )


def fit_mlp(x: pd.DataFrame, y: np.ndarray, seed: int):
    import torch
    from torch import nn

    torch.manual_seed(seed)
    torch.set_num_threads(THREADS["mlp"])
    center = {}

    def prepare(frame: pd.DataFrame):
        values = np.log1p(frame[NUMERIC].to_numpy(dtype="float64"))
        missing = np.isnan(values)
        if not center:
            center["mean"] = np.nanmean(values, axis=0)
            center["std"] = np.nanstd(values, axis=0) + 1e-9
        values = np.where(missing, 0, (values - center["mean"]) / center["std"])
        categories = np.eye(len(CATEGORIES))[frame["category"].to_numpy(dtype=int)]
        return torch.from_numpy(np.hstack([values, missing, categories]).astype("float32"))

    inputs, target = prepare(x), torch.from_numpy(y.astype("float32"))
    net = nn.Sequential(
        *(nn.Linear(inputs.shape[1], 128), nn.ReLU(), nn.Dropout(0.2)),
        *(nn.Linear(128, 64), nn.ReLU(), nn.Linear(64, 1)),
    )
    loss_of = nn.BCEWithLogitsLoss(pos_weight=(1 - target).sum() / target.sum())
    optimizer = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=1e-4)
    for _ in range(15):
        for ids in torch.randperm(len(target)).split(1024):
            optimizer.zero_grad(set_to_none=True)
            loss_of(net(inputs[ids]).squeeze(1), target[ids]).backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            optimizer.step()
    net.eval()

    def predict(frame: pd.DataFrame) -> np.ndarray:
        with torch.inference_mode():
            return net(prepare(frame)).squeeze(1).numpy()

    return predict


def fit(name: str, df: pd.DataFrame, features: list[str], seed: int):
    x, y = table(df, features), df["is_fraud"].to_numpy()
    if name == "logistic":
        model = make_logistic().fit(x.astype({"category": str}), y)
        return lambda frame: model.predict_proba(frame.astype({"category": str}))[:, 1]
    codes = x.assign(category=x["category"].cat.codes)
    if name == "mlp":
        predict = fit_mlp(codes, y, seed)
    else:
        model = trees(name, seed, (y == 0).sum() / y.sum()).fit(codes, y)

        def predict(frame: pd.DataFrame) -> np.ndarray:
            return model.predict_proba(frame)[:, 1]

    return lambda frame: predict(frame.assign(category=frame["category"].cat.codes))


def cut(df: pd.DataFrame, name: str) -> pd.DataFrame:
    start, end = SPLITS[name]
    return df[(df["ts"] >= start) & (df["ts"] < end)]


def run(seed: int, names: tuple[str, ...]) -> list[dict]:
    worlds = {}
    for world in WORLDS:
        df = pd.read_parquet(STUDY / f"features_{seed}_{world}.parquet")
        df["category"] = pd.Categorical(df["category"], categories=CATEGORIES)
        worlds[world] = df
    rows = []
    for features_name, features in FEATURE_SETS.items():
        tests = {w: cut(df, "test") for w, df in worlds.items()}
        inputs = {w: table(df, features) for w, df in tests.items()}
        for source in WORLDS:
            train = cut(worlds[source], "train")
            for name in names:
                predict = fit(name, train, features, seed)
                row = {"seed": seed, "features": features_name, "model": name, "train": source}
                for w in WORLDS:
                    row[w] = float(
                        average_precision_score(tests[w]["is_fraud"], predict(inputs[w]))
                    )
                print(row, flush=True)
                rows.append(row)
    return rows


def interval(values: np.ndarray) -> dict:
    half = t.ppf(0.975, len(values) - 1) * values.std(ddof=1) / np.sqrt(len(values))
    return {
        "mean": float(values.mean()),
        "low": float(values.mean() - half),
        "high": float(values.mean() + half),
    }


# 이름: (학습한 데이터, 시험한 데이터)
CELLS = {
    "removed": ("removed", "removed"),
    "removed_to_kept": ("removed", "kept"),
    "kept": ("kept", "kept"),
    "repaired": ("repaired", "repaired"),
    "repaired_to_kept": ("repaired", "kept"),
}


def summary() -> None:
    files = sorted(STUDY.glob("models_*.json"))
    df = pd.DataFrame([row for path in files for row in json.loads(path.read_text())])

    def score(cell: str, features: str, model: str) -> np.ndarray:
        source, target = CELLS[cell]
        part = df[(df["train"] == source) & (df["features"] == features) & (df["model"] == model)]
        return part.sort_values("seed")[target].to_numpy()

    result = {"seeds": int(df["seed"].nunique()), "scores": [], "pairs": [], "history_gain": []}
    for features in FEATURE_SETS:
        for model in MODELS:
            cells = {c: interval(score(c, features, model)) for c in CELLS}
            result["scores"].append({"features": features, "model": model, **cells})
        for a, b in combinations(MODELS, 2):
            gaps = {c: score(c, features, a) - score(c, features, b) for c in CELLS}
            change = {c: interval(gaps["removed"] - gaps[c]) for c in CELLS if c != "removed"}
            row = {c: interval(v) for c, v in gaps.items()}
            row = {"features": features, "a": a, "b": b, **row, "change": change}
            result["pairs"].append(row)
    for model in MODELS:
        gains = {c: score(c, "history", model) - score(c, "no_history", model) for c in CELLS}
        change = {c: interval(gains["removed"] - gains[c]) for c in CELLS if c != "removed"}
        row = {"model": model, **{c: interval(v) for c, v in gains.items()}, "change": change}
        result["history_gain"].append(row)
    path = REPORTS / "study_models.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    command, *seeds = sys.argv[1:]
    if command == "summary":
        summary()
    for value in seeds:
        path = STUDY / f"models_{value}_{command}.json"
        if not path.exists():
            path.write_text(json.dumps(run(int(value), GROUPS[command]), indent=1) + "\n")
