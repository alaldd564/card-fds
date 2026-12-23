"""LightGBM을 기준선과 같은 조건에서 비교하고, 좋은 성능의 이유를 점검한다."""

import json
import sys

import duckdb
import numpy as np

from fds.features import FEATURES, load_split
from fds.metrics import best_threshold, summarize
from fds.model import train
from fds.paths import DB, REPORTS

# 점검용 모델은 빠르게 학습한다. 서로 비교할 때만 쓰고 최종 모델 수치와 섞지 않는다
FAST = {"learning_rate": 0.1, "n_estimators": 300}


def evaluate_on(valid, model, features) -> dict:
    y, score = valid["is_fraud"].to_numpy(), model.predict_proba(valid[features])[:, 1]
    result = summarize(y, score, best_threshold(y, score))
    return {**result, "trees": model.best_iteration_, "mean_score": float(score.mean())}


def main() -> None:
    with duckdb.connect(str(DB), read_only=True) as con:
        train_df, valid = load_split(con, "train"), load_split(con, "valid")
    result = {"model": evaluate_on(valid, train(train_df), FEATURES)}

    shuffled = train_df.copy()
    shuffled["is_fraud"] = np.random.default_rng(0).permutation(shuffled["is_fraud"].to_numpy())
    result["shuffled_labels"] = evaluate_on(valid, train(shuffled, **FAST), FEATURES)

    result["fast_reference"] = evaluate_on(valid, train(train_df, **FAST), FEATURES)
    result["without"] = {}
    for name in FEATURES:
        kept = [f for f in FEATURES if f != name]
        result["without"][name] = evaluate_on(valid, train(train_df, kept, **FAST), kept)
        print(name, round(result["without"][name]["pr_auc"], 4), file=sys.stderr)
    only = ["amount", "hour", "category"]
    result["only_transaction"] = evaluate_on(valid, train(train_df, only, **FAST), only)

    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "model.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
