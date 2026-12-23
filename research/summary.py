"""시드별 결과를 모아 PROTOCOL.md의 가설을 계산하고 reports/study.json과 그림으로 남긴다."""

import json

import numpy as np
import pandas as pd
from scipy import stats
from worlds import STUDY

from fds.charts import plt
from fds.paths import REPORTS

CONFIRM = range(201, 211)
LEGACY = range(301, 304)
METRICS = {
    "pr_auc": "PR-AUC",
    "recall_after_legit_fpr_0.1pct": "정상 거래 뒤 사기의 재현율(오경보율 0.1%)",
}


def read(kind: str, seeds: range) -> pd.DataFrame:
    """아직 돌리지 않은 시드는 건너뛴다. 하나도 없으면 빈 표를 돌려준다."""
    empty = pd.DataFrame(columns=["seed", "features", "model", "train", "test"])
    paths = [STUDY / f"{kind}_{seed}.json" for seed in seeds]
    return pd.concat([empty, *(pd.read_json(p) for p in paths if p.exists())], ignore_index=True)


def interval(values: pd.Series) -> dict:
    """생성기 시드를 반복 단위로 본 평균과 95% t 구간."""
    n, mean, error = len(values), values.mean(), stats.sem(values)
    half = stats.t.ppf(0.975, n - 1) * error
    return {"n": n, "mean": mean, "low": mean - half, "high": mean + half}


def pick(df: pd.DataFrame, metric: str, train: str, test: str) -> pd.Series:
    rows = df[(df["train"] == train) & (df["test"] == test)]
    return rows.set_index("seed")[metric].sort_index()


def contrasts(df: pd.DataFrame, metric: str) -> dict:
    get = lambda train, test: pick(df, metric, train, test)  # noqa: E731
    return {
        "removed_removed": interval(get("removed", "removed")),
        "removed_kept": interval(get("removed", "kept")),
        "kept_kept": interval(get("kept", "kept")),
        "repaired_kept": interval(get("repaired", "kept")),
        "repaired_repaired": interval(get("repaired", "repaired")),
        "inflation": interval(get("removed", "removed") - get("removed", "kept")),
        "repair_vs_kept": interval(get("repaired", "kept") - get("kept", "kept")),
        "repair_gain": interval(get("repaired", "kept") - get("removed", "kept")),
        "repaired_test_bias": interval(get("removed", "repaired") - get("removed", "kept")),
    }


def draw(result: dict) -> None:
    names = {
        "transaction/lightgbm": "거래 정보만",
        "history_no_recent/lightgbm": "평소 금액까지",
        "history/lightgbm": "최근 하루까지",
        "sequence/gru": "GRU(거래 순서)",
    }
    names = {key: label for key, label in names.items() if key in result}
    fig, axes = plt.subplots(1, 2, figsize=(9, 2.9), sharey=True, layout="constrained")
    for ax, (metric, title) in zip(axes, METRICS.items(), strict=True):
        for i, key in enumerate(names):
            r = result[key][metric]["inflation"]
            ax.plot([r["low"], r["high"]], [i, i], color="black", lw=1.5)
            ax.plot(r["mean"], i, "o", color="black", ms=6)
        ax.axvline(0, color="#999", lw=1)
        ax.set_title(title, loc="left", fontsize=10)
        ax.set_xlabel("규칙 때문에 부풀려진 크기")
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(left=False)
    axes[0].set_yticks(range(len(names)), names.values())
    axes[0].invert_yaxis()
    fig.savefig(REPORTS / "study.png", dpi=200)


def main() -> None:
    frames = {"confirm": read("result", CONFIRM), "sequence": read("sequence", CONFIRM)}
    result = {}
    for df in frames.values():
        for (features, model), group in df.groupby(["features", "model"]):
            metrics = [*METRICS, "roc_auc", "recall", "precision", "recall_first"]
            result[f"{features}/{model}"] = {m: contrasts(group, m) for m in metrics}
    legacy = read("result", LEGACY)
    result["legacy_2020"] = {
        f"{features}/{model}": {m: contrasts(group, m) for m in METRICS}
        for (features, model), group in legacy.groupby(["features", "model"])
    }
    text = json.dumps(result, ensure_ascii=False, indent=1, default=float)
    (REPORTS / "study.json").write_text(text + "\n", encoding="utf-8")
    draw(result)
    for key, metrics in result.items():
        if key == "legacy_2020":
            continue
        for metric in METRICS:
            r = metrics[metric]
            line = " ".join(
                f"{k}={v['mean']:.4f}[{v['low']:.4f},{v['high']:.4f}]" for k, v in r.items()
            )
            print(key, metric, f"n={r['inflation']['n']}", line)


if __name__ == "__main__":
    np.seterr(all="raise")
    main()
