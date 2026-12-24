"""운영 중인 모델의 입력, 성적, 비용이 기준 기간과 달라졌는지 본다.

입력 변화는 라벨 없이 바로 알 수 있고, 성적은 사기가 확인된 뒤에야 알 수 있다.
경보 기준은 성적이 나빠졌다는 이유만으로 바꾸지 않는다. 다시 정했을 때 비용이 줄어야 바꾼다.
"""

import numpy as np
import pandas as pd

from fds.metrics import COST, best_threshold

# 신용평가에서 흔히 쓰는 관례. 이 데이터에 맞춰 고른 값이 아니다
PSI_WATCH, PSI_SHIFT = 0.1, 0.25
DRAWS = 2000


def psi(reference: pd.Series, current: pd.Series, bins: int = 10) -> float:
    """두 기간의 분포 차이(Population Stability Index). 기준 기간의 십분위로 나눠 비교한다."""
    if isinstance(reference.dtype, pd.CategoricalDtype):
        codes = [s.cat.codes.to_numpy() for s in (reference, current)]
        size = len(reference.cat.categories)
    else:
        inner = np.linspace(0, 1, bins + 1)[1:-1]
        edges = np.unique(reference.quantile(inner))
        codes = [
            np.where(s.isna(), -1, np.searchsorted(edges, s, side="right"))
            for s in (reference, current)
        ]
        size = len(edges) + 1
    # 빈칸(-1)도 한 묶음으로 센다. 한쪽이 비어도 계산되게 작은 값을 더한다
    before, after = (np.bincount(c + 1, minlength=size + 1) / len(c) + 1e-4 for c in codes)
    return float(((after - before) * np.log(after / before)).sum())


def card_counts(df: pd.DataFrame, threshold: float) -> pd.DataFrame:
    """카드마다 잡은 사기, 오경보, 놓친 사기 수."""
    alarm, fraud = df["score"].ge(threshold), df["is_fraud"].eq(1)
    outcome = pd.DataFrame({"tp": alarm & fraud, "fp": alarm & ~fraud, "fn": ~alarm & fraud})
    return outcome.groupby(df["card_id"]).sum()


def resample(per_card: pd.DataFrame) -> np.ndarray:
    """카드를 다시 뽑아 합계를 구한다. 한 카드의 거래는 서로 닮아 거래 단위로 뽑지 않는다."""
    values = per_card.to_numpy()
    picks = np.random.default_rng(42).integers(0, len(values), (DRAWS, len(values)))
    return values[picks].sum(axis=1)


def interval(draws: np.ndarray) -> tuple[float, float]:
    low, high = np.nanquantile(draws, [0.025, 0.975])
    return float(low), float(high)


def reset_saving(df: pd.DataFrame, threshold: float, folds: int = 5) -> dict:
    """기준값을 다시 정하면 줄어드는 비용.

    같은 거래로 기준값을 정하고 평가하면 언제나 좋아 보인다.
    그래서 카드를 나눠 한쪽에서 정한 기준값을 다른 쪽에서 평가한다.
    """
    cards = np.sort(df["card_id"].unique())
    fold = np.random.default_rng(42).permutation(len(cards)) % folds
    group = pd.Series(fold, index=cards)[df["card_id"]].to_numpy()
    parts = []
    for k in range(folds):
        rest, held = df[group != k], df[group == k]
        fresh = best_threshold(rest["is_fraud"].to_numpy(), rest["score"].to_numpy())
        change = card_counts(held, threshold) - card_counts(held, fresh)
        parts.append(change["fn"] * COST.missed_fraud + change["fp"] * COST.false_alarm)
    saving = pd.concat(parts)
    low, high = interval(resample(saving.to_frame())[:, 0])
    return {"saving": float(saving.sum()), "low": low, "high": high}


def judge(shift: float, precision_high: float, recall_high: float, reference: dict, low: float):
    """입력이 달라졌는지, 성적이 나빠졌는지, 기준값을 다시 정할지 차례로 답한다."""
    worse = [
        name
        for name, high, before in (
            ("정밀도", precision_high, reference["precision"]),
            ("재현율", recall_high, reference["recall"]),
        )
        if high < before
    ]
    return {
        "input": "변함" if shift >= PSI_SHIFT else "지켜봄" if shift >= PSI_WATCH else "비슷함",
        "worse": worse,
        "reset": low > 0,
    }


def review(reference: pd.DataFrame, current: pd.DataFrame, threshold: float, features) -> dict:
    """한 기간을 기준 기간과 비교한다."""
    base, now = card_counts(reference, threshold).sum(), card_counts(current, threshold)
    before = {
        "precision": base["tp"] / (base["tp"] + base["fp"]),
        "recall": base["tp"] / (base["tp"] + base["fn"]),
        "false_alarm_rate": base["fp"] / reference["is_fraud"].eq(0).sum(),
    }
    tp, fp, fn = now.sum()
    draws = resample(now).T
    with np.errstate(invalid="ignore"):  # 경보나 사기가 하나도 안 뽑힌 표본은 구간에서 뺀다
        precision = interval(draws[0] / (draws[0] + draws[1]))
        recall = interval(draws[0] / (draws[0] + draws[2]))
    fraud_rate = current["is_fraud"].mean()
    # 모델은 그대로이고 사기 비율만 바뀌었다면 정밀도가 얼마였을지
    caught, false = before["recall"] * fraud_rate, before["false_alarm_rate"] * (1 - fraud_rate)
    shifts = {name: psi(reference[name], current[name]) for name in features}
    reset = reset_saving(current, threshold)
    return {
        "transactions": len(current),
        "frauds": int(tp + fn),
        "alerts_per_day": float((tp + fp) / current["ts"].dt.date.nunique()),
        "caught_per_day": float(tp / current["ts"].dt.date.nunique()),
        "precision": float(tp / (tp + fp)),
        "precision_95": precision,
        "precision_if_only_rate_changed": float(caught / (caught + false)),
        "recall": float(tp / (tp + fn)),
        "recall_95": recall,
        "false_alarm_rate": float(fp / current["is_fraud"].eq(0).sum()),
        "cost": float(fn * COST.missed_fraud + fp * COST.false_alarm),
        "psi": shifts,
        "reset": reset,
        "verdict": judge(max(shifts.values()), precision[1], recall[1], before, reset["low"]),
    }
