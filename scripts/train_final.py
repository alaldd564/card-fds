"""최종 모델을 학습하고 검증 구간의 총비용으로 기준값을 정해 artifacts/에 저장한다."""

import json

import duckdb

from fds.features import FEATURES, SPLITS, load_split
from fds.metrics import COST, best_threshold, summarize
from fds.model import train
from fds.paths import ARTIFACTS, DB


def main() -> None:
    with duckdb.connect(str(DB), read_only=True) as con:
        train_df, valid = load_split(con, "train"), load_split(con, "valid")
    model = train(train_df)
    y, score = valid["is_fraud"].to_numpy(), model.predict_proba(valid[FEATURES])[:, 1]
    threshold = best_threshold(y, score)
    ARTIFACTS.mkdir(exist_ok=True)
    model.booster_.save_model(ARTIFACTS / "model.txt")
    meta = {
        "version": "1.0.0",
        "threshold": threshold,
        "features": FEATURES,
        "cost": {"missed_fraud": COST.missed_fraud, "false_alarm": COST.false_alarm},
        "splits": {k: [t.date().isoformat() for t in v] for k, v in SPLITS.items()},
        "valid": summarize(y, score, threshold),
    }
    text = json.dumps(meta, ensure_ascii=False, indent=2) + "\n"
    (ARTIFACTS / "model.json").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
