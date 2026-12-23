"""학습 데이터와 시험 데이터를 엇갈려 평가한다.

실행: python research/matrix.py SEED...
결과는 data/study/result_SEED.json에 쓴다. 설계는 research/PROTOCOL.md를 따른다.
"""

import json
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score
from worlds import STUDY, WORLDS, build

from fds.baselines import make_logistic
from fds.features import CATEGORIES, FEATURES, SPLITS
from fds.metrics import best_threshold, confusion_at
from fds.model import train

FEATURE_SETS = {
    # 이력을 보지 않으면 지워진 거래도 볼 수 없다. 효과가 없어야 하는 대조군이다
    "transaction": ["amount", "hour", "weekday", "category"],
    # 카드의 평소 금액은 보지만 최근 하루의 거래는 보지 않는다
    "history_no_recent": [
        "amount",
        "hour",
        "weekday",
        "category",
        "amount_vs_card",
        "amount_vs_category",
    ],
    "history": FEATURES,
}
FAST = {"learning_rate": 0.1, "n_estimators": 400}


def split(df: pd.DataFrame, name: str) -> pd.DataFrame:
    start, end = SPLITS[name]
    return df[(df["ts"] >= start) & (df["ts"] < end)]


def logistic(df: pd.DataFrame, features: list[str]):
    # make_logistic은 모든 피처를 쓰므로 빠진 열은 상수로 채운다
    model = make_logistic()
    model.fit(filled(df, features), df["is_fraud"])
    return lambda x: model.predict_proba(filled(x, features))[:, 1]


def filled(df: pd.DataFrame, features: list[str]) -> pd.DataFrame:
    unused = [f for f in FEATURES if f not in features]
    return df[FEATURES].assign(**dict.fromkeys(unused, 0.0))


def lightgbm(df: pd.DataFrame, features: list[str]):
    model = train(df, features, **FAST)
    return lambda x: model.predict_proba(x[features])[:, 1]


MODELS = {"logistic": logistic, "lightgbm": lightgbm}


def evaluate(df: pd.DataFrame, score: np.ndarray, threshold: float, mixed: pd.Series) -> dict:
    y = df["is_fraud"].to_numpy()
    cm = confusion_at(y, score, threshold)
    fraud = y == 1
    alarm = score >= threshold
    # 사기 직전 24시간 안에 주인이 카드를 쓴 경우. 어느 거래인지는 kept에서 정한다
    after_legit = fraud & df["tx_id"].isin(mixed).to_numpy()
    first = fraud & ~df["card_id"].where(fraud).duplicated().to_numpy()
    legit_scores = np.sort(score[~fraud])[::-1]
    budget = legit_scores[int(len(legit_scores) * 0.001)]
    return {
        "pr_auc": average_precision_score(y, score),
        "roc_auc": roc_auc_score(y, score),
        "recall": cm.tp / (cm.tp + cm.fn),
        "precision": cm.tp / max(cm.tp + cm.fp, 1),
        "recall_after_legit": alarm[after_legit].mean(),
        "recall_other": alarm[fraud & ~after_legit].mean(),
        "recall_first": alarm[first].mean(),
        "recall_fpr_0.1pct": (score[fraud] > budget).mean(),
        "recall_after_legit_fpr_0.1pct": (score[after_legit] > budget).mean(),
        "n_fraud": int(fraud.sum()),
        "n_after_legit": int(after_legit.sum()),
        "n_first": int(first.sum()),
    }


def frauds_after_legit(kept: pd.DataFrame) -> pd.Series:
    """같은 날, 사기보다 먼저 일어난 정상 거래가 있는 사기."""
    day = kept["ts"].dt.normalize()
    legit = kept[kept["is_fraud"] == 0]
    first_legit = legit.groupby([legit["card_id"], day[legit.index]])["ts"].min()
    fraud = kept[kept["is_fraud"] == 1]
    keys = pd.MultiIndex.from_arrays([fraud["card_id"], day[fraud.index]])
    earliest = first_legit.reindex(keys).to_numpy()
    return fraud["tx_id"][earliest < fraud["ts"].to_numpy()]


def run(seed: int) -> list[dict]:
    worlds = build(seed)
    for df in worlds.values():
        df["category"] = pd.Categorical(df["category"], categories=CATEGORIES)
    mixed = frauds_after_legit(worlds["kept"])
    rows = []
    for features_name, features in FEATURE_SETS.items():
        for model_name, fit in MODELS.items():
            for source in WORLDS:
                predict = fit(split(worlds[source], "train"), features)
                valid = split(worlds[source], "valid")
                threshold = best_threshold(valid["is_fraud"].to_numpy(), predict(valid))
                for target in WORLDS:
                    test = split(worlds[target], "test")
                    result = evaluate(test, predict(test), threshold, mixed)
                    rows.append(
                        {
                            "seed": seed,
                            "features": features_name,
                            "model": model_name,
                            "train": source,
                            "test": target,
                            **{k: float(v) for k, v in result.items()},
                        }
                    )
                print(seed, features_name, model_name, source, flush=True)
    return rows


if __name__ == "__main__":
    for value in sys.argv[1:]:
        rows = run(int(value))
        (STUDY / f"result_{value}.json").write_text(json.dumps(rows, indent=1) + "\n")
