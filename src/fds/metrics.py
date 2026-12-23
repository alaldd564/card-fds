"""점수와 정답으로 PR-AUC를 구하고, 총비용이 가장 낮은 경보 기준값을 찾는다."""

import numpy as np
from sklearn.metrics import average_precision_score

from fds.cost import ConfusionMatrix, CostAssumption, evaluate

# docs/problem-definition.md의 연습용 가정(원)
COST = CostAssumption(missed_fraud=300_000, false_alarm=5_000)


def confusion_at(y: np.ndarray, score: np.ndarray, threshold: float) -> ConfusionMatrix:
    """점수가 기준값 이상이면 경보를 울린다."""
    y, alarm = np.asarray(y).astype(bool), np.asarray(score) >= threshold
    return ConfusionMatrix(
        tp=int((alarm & y).sum()),
        fp=int((alarm & ~y).sum()),
        fn=int((~alarm & y).sum()),
        tn=int((~alarm & ~y).sum()),
    )


def best_threshold(y: np.ndarray, score: np.ndarray, cost: CostAssumption = COST) -> float:
    """총비용이 가장 낮은 기준값. 경보를 하나도 울리지 않는 편이 싸면 inf를 돌려준다."""
    y, score = np.asarray(y), np.asarray(score)
    order = np.argsort(-score, kind="stable")
    y_sorted, s_sorted = y[order], score[order]
    # 점수가 같은 거래는 나눌 수 없으므로 같은 점수 묶음의 끝에서만 자른다
    cut = np.append(np.flatnonzero(np.diff(s_sorted)), len(s_sorted) - 1)
    tp = np.cumsum(y_sorted)[cut]
    fp = cut + 1 - tp
    total = (y.sum() - tp) * cost.missed_fraud + fp * cost.false_alarm
    best = int(np.argmin(total))
    if total[best] >= y.sum() * cost.missed_fraud:
        return float("inf")
    return float(s_sorted[cut[best]])


def summarize(
    y: np.ndarray, score: np.ndarray, threshold: float, cost: CostAssumption = COST
) -> dict:
    cm = confusion_at(y, score, threshold)
    result = evaluate(cm, cost)
    return {
        "pr_auc": float(average_precision_score(y, score)),
        "threshold": threshold,
        "recall": result.recall,
        "precision": result.precision,
        "false_alarm_rate": result.false_alarm_rate,
        "accuracy": result.accuracy,
        "total_cost": result.total_cost,
        "tp": cm.tp,
        "fp": cm.fp,
        "fn": cm.fn,
        "tn": cm.tn,
    }
