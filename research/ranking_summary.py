"""ranking.py의 점수로 모델 순위, 이력 피처의 효과, 신고 지연의 효과를 원본과 보정본에서 비교한다.

실행: PYTHONPATH=research python research/ranking_summary.py    # reports/study_ranking.json
구간은 카드를 1,000번 다시 뽑아 구한다. 시드별 PR-AUC의 평균을 다시 뽑으므로 학습의 우연은
들어 있지 않다. 시드 사이의 표준편차를 따로 적는다.
"""

import json
from itertools import combinations
from multiprocessing import get_context

import numpy as np
import pandas as pd
from published import DRAWS, Ranked
from ranking import OUT, WORLDS

from fds.paths import REPORTS

MODELS = ("logistic", "random_forest", "xgboost", "lightgbm", "mlp", "lstm")
# 이름: (학습한 데이터, 시험한 데이터)
CELLS = {
    "original": ("original", "original"),
    "original_to_repaired": ("original", "repaired"),
    "repaired": ("repaired", "repaired"),
}
TESTS = {}


def read_tests() -> dict:
    parts = {}
    for world in WORLDS:
        df = pd.read_parquet(
            OUT / f"{world}.parquet", columns=["entity_id", "is_fraud", "split"]
        ).query("split == 'test'")
        parts[world] = (df["entity_id"].astype(str).to_numpy(), df["is_fraud"].to_numpy(int))
    cards = np.unique(np.concatenate([cards for cards, _ in parts.values()]))
    rng = np.random.default_rng(0)
    # 첫 줄은 다시 뽑지 않은 원래 값이다
    weights = [np.ones(len(cards))]
    for _ in range(DRAWS):
        weights.append(np.bincount(rng.integers(len(cards), size=len(cards)), minlength=len(cards)))
    return {
        "weights": weights,
        **{w: (np.searchsorted(cards, names), y) for w, (names, y) in parts.items()},
    }


def score(job: tuple[str, str]) -> np.ndarray:
    """파일 하나의 시드별 PR-AUC. 모양은 (시드, 1 + 다시 뽑은 횟수)다."""
    if not TESTS:
        TESTS.update(read_tests())
    name, world = job
    codes, y = TESTS[world]
    ranked = [Ranked(y, s) for s in np.load(OUT / f"{name}.npz")[world]]
    return np.array([[r.pr_auc(w[codes]) for w in TESTS["weights"]] for r in ranked])


def files(model: str, features: str, source: str) -> list[str]:
    """features는 표 모델의 피처 묶음이거나 LSTM의 신고 지연 이름이다."""
    if model != "lstm":
        return [f"{model}-{features}-{source}"]
    return sorted(path.stem for path in OUT.glob(f"lstm_{features}-*-{source}.npz"))


def interval(draws: np.ndarray) -> dict:
    low, high = np.quantile(draws[1:], [0.025, 0.975])
    return {"mean": float(draws[0]), "low": float(low), "high": float(high)}


def compare(first: dict, second: dict) -> dict:
    """칸마다 두 점수의 차이와, 그 차이가 원본에서 얼마나 달라졌는지."""
    gaps = {cell: first[cell].mean(axis=0) - second[cell].mean(axis=0) for cell in CELLS}
    change = {c: interval(gaps["original"] - gaps[c]) for c in CELLS if c != "original"}
    return {**{cell: interval(gap) for cell, gap in gaps.items()}, "change": change}


def main() -> None:
    wanted = {
        **{(m, f): (m, f) for m in MODELS[:-1] for f in ("full", "no_history")},
        **{("lstm", regime): ("lstm", regime) for regime in ("off", "on", "slow")},
    }
    jobs = {
        (key, cell): [(name, target) for name in files(*key, source)]
        for key in wanted
        for cell, (source, target) in CELLS.items()
    }
    flat = sorted({job for group in jobs.values() for job in group})
    with get_context("spawn").Pool(4) as pool:
        found = dict(zip(flat, pool.map(score, flat, chunksize=1), strict=True))
    table = {
        key: {cell: np.vstack([found[job] for job in jobs[key, cell]]) for cell in CELLS}
        for key in wanted
    }

    result = {"scores": [], "pairs": [], "history_gain": [], "label_delay": []}
    for (model, features), cells in table.items():
        row = {"model": model, "features": features, "seeds": len(cells["original"])}
        for cell, values in cells.items():
            spread = float(values[:, 0].std(ddof=1)) if len(values) > 1 else None
            row[cell] = {**interval(values.mean(axis=0)), "seed_sd": spread}
        result["scores"].append(row)
    main_table = {m: table[m, "off" if m == "lstm" else "full"] for m in MODELS}
    for a, b in combinations(MODELS, 2):
        result["pairs"].append({"a": a, "b": b, **compare(main_table[a], main_table[b])})
    for model in MODELS[:-1]:
        gain = compare(table[model, "full"], table[model, "no_history"])
        result["history_gain"].append({"model": model, **gain})
    for regime in ("on", "slow"):
        # 지연 실험은 시드가 더 적으므로 같은 시드끼리 비교한다
        delayed = table["lstm", regime]
        base = {cell: table["lstm", "off"][cell][: len(delayed[cell])] for cell in CELLS}
        result["label_delay"].append({"regime": regime, **compare(delayed, base)})
    path = REPORTS / "study_ranking.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
