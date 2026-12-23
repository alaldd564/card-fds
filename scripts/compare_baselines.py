"""검증 구간에서 기준선을 비교해 reports/baseline.json에 저장한다."""

import json

import duckdb
import numpy as np

from fds.baselines import make_logistic, rule_score
from fds.features import FEATURES, load_split
from fds.metrics import best_threshold, summarize
from fds.paths import DB, REPORTS


def main() -> None:
    with duckdb.connect(str(DB), read_only=True) as con:
        train, valid = load_split(con, "train"), load_split(con, "valid")
    logistic = make_logistic().fit(train[FEATURES], train["is_fraud"])
    y = valid["is_fraud"].to_numpy()
    scores = {
        "경보 없음": np.zeros(len(y)),
        "단순 규칙": rule_score(valid),
        "로지스틱 회귀": logistic.predict_proba(valid[FEATURES])[:, 1],
    }
    result = {name: summarize(y, s, best_threshold(y, s)) for name, s in scores.items()}
    result["경보 없음"]["threshold"] = None
    REPORTS.mkdir(exist_ok=True)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    (REPORTS / "baseline.json").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
