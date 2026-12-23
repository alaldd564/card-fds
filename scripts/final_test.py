"""테스트 구간을 한 번만 평가한다. 결과가 이미 있으면 다시 평가하지 않는다."""

import json
import sys

import duckdb
import lightgbm as lgb
import numpy as np

from fds.features import FEATURES, load_split
from fds.metrics import summarize
from fds.paths import ARTIFACTS, DB, REPORTS

OUTPUT = REPORTS / "final_test.json"


def interval(df, threshold: float, repeats: int = 500) -> dict:
    """카드를 다시 뽑아 구한 95% 구간. 한 카드의 거래는 서로 닮아 거래 단위로 뽑지 않는다."""
    alarm, fraud = df["score"].ge(threshold), df["is_fraud"].eq(1)
    per_card = (
        df.assign(tp=alarm & fraud, fp=alarm & ~fraud, fn=~alarm & fraud)
        .groupby("card_id")[["tp", "fp", "fn"]]
        .sum()
        .to_numpy()
    )
    rng = np.random.default_rng(42)
    picks = rng.integers(0, len(per_card), (repeats, len(per_card)))
    tp, fp, fn = per_card[picks].sum(axis=1).T
    quantiles = {"recall": tp / (tp + fn), "precision": tp / (tp + fp)}
    return {k: [float(q) for q in np.quantile(v, [0.025, 0.975])] for k, v in quantiles.items()}


def main() -> None:
    if OUTPUT.exists():
        sys.exit(f"이미 평가했습니다: {OUTPUT}\n기준값이나 모델을 이 결과에 맞춰 고치지 마세요.")
    meta = json.loads((ARTIFACTS / "model.json").read_text(encoding="utf-8"))
    booster = lgb.Booster(model_file=ARTIFACTS / "model.txt")
    with duckdb.connect(str(DB), read_only=True) as con:
        df = load_split(con, "test")
    df["score"] = booster.predict(df[FEATURES])
    result = summarize(df["is_fraud"].to_numpy(), df["score"].to_numpy(), meta["threshold"])
    first = df[df["is_fraud"].eq(1)].drop_duplicates("card_id")
    result["first_fraud_recall"] = float(first["score"].ge(meta["threshold"]).mean())
    result["first_fraud_count"] = len(first)
    result["interval_95"] = interval(df, meta["threshold"])
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(OUTPUT.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
