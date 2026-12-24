"""사기 주변에서 정상 거래가 사라졌는지 모델 없이 센다. 설계는 research/PROTOCOL.md를 따른다.

거래 표에는 entity, ts, label 열이 있어야 한다.
"""

import numpy as np
import pandas as pd

DRAWS = 1000
LAGS = [7 * week for week in (-4, -3, -2, -1, 1, 2, 3, 4)]
OFFSETS = (-3, -2, -1, 1, 2, 3)
ERASED_BELOW = 0.5
# 비교일이 있는 사기 날이 이보다 적으면 남은 날이 전체를 대표하지 못한다
MIN_COVERAGE = 0.1
DAY = 86_400


class Counter:
    """(계정, 날짜, 하루 중 시각) 순서로 정렬해 두고, 어느 계정-일의 거래 수든 바로 센다."""

    def __init__(self, entity: np.ndarray, second: np.ndarray, span: int) -> None:
        self.span = span * DAY
        self.keys = np.sort(entity * self.span + second)

    def between(self, entity: np.ndarray, start: np.ndarray, end: np.ndarray) -> np.ndarray:
        base = entity * self.span
        low = np.searchsorted(self.keys, base + np.clip(start, 0, self.span))
        high = np.searchsorted(self.keys, base + np.clip(end, 0, self.span))
        return high - low

    def day(self, entity: np.ndarray, day: np.ndarray) -> np.ndarray:
        return self.between(entity, day * DAY, (day + 1) * DAY)


def ratio(entity: np.ndarray, seen: np.ndarray, expected: np.ndarray, rng) -> dict:
    """합의 비율과, 계정을 다시 뽑아 구한 95% 구간."""
    if not len(entity) or expected.sum() == 0:
        return {"ratio": None, "low": None, "high": None, "seen": 0.0, "expected": 0.0}
    _, codes = np.unique(entity, return_inverse=True)
    top, bottom = np.bincount(codes, seen), np.bincount(codes, expected)
    draws = []
    for _ in range(DRAWS):
        pick = rng.integers(len(top), size=len(top))
        if bottom[pick].sum() > 0:
            draws.append(top[pick].sum() / bottom[pick].sum())
    low, high = np.quantile(draws, [0.025, 0.975])
    return {
        "ratio": float(seen.sum() / expected.sum()),
        "low": float(low),
        "high": float(high),
        "seen": float(seen.sum()),
        "expected": float(expected.sum()),
    }


def verdict(result: dict) -> str:
    negatives, total, before = result["negatives"], result["all"], result["before"]
    covered = result["compared_days"] >= MIN_COVERAGE * result["fraud_days"]
    if negatives["ratio"] is None or not covered:
        return "감사할 수 없음"
    if before is not None and before["ratio"] is not None and before["high"] < ERASED_BELOW:
        return "지움"
    if negatives["high"] < 1 and total["low"] <= 1 <= total["high"]:
        return "바꿔 붙임"
    if negatives["low"] <= 1 <= negatives["high"] and total["low"] > 1:
        return "끼워 넣음"
    return "이름 없음"


def audit(df: pd.DataFrame, daily: bool = False) -> dict:
    """daily는 시각 없이 날짜만 있는 데이터라는 뜻이다. 이때 before를 구하지 않는다."""
    entity, names = pd.factorize(df["entity"])
    entity = entity.astype(np.int64)
    ts = df["ts"].to_numpy("datetime64[s]").astype(np.int64)
    second = ts - ts.min() // DAY * DAY
    day, label = second // DAY, df["label"].to_numpy().astype(bool)
    span = int(day.max()) + 1
    negatives = Counter(entity[~label], second[~label], span)
    everything = Counter(entity, second, span)

    first = np.full(len(names), span)
    last = np.full(len(names), -1)
    np.minimum.at(first, entity, day)
    np.maximum.at(last, entity, day)

    frauds = pd.DataFrame({"entity": entity[label], "day": day[label], "second": second[label]})
    days = frauds.groupby(["entity", "day"], as_index=False)["second"].min()
    who, when = days["entity"].to_numpy(), days["day"].to_numpy()
    clock = days["second"].to_numpy() - when * DAY
    fraud_keys = who * span + when

    def usable(target: np.ndarray) -> np.ndarray:
        inside = (target >= first[who]) & (target <= last[who])
        return inside & ~np.isin(who * span + target, fraud_keys)

    # 비교일 평균: (정상 거래, 전체 거래, 첫 사기 시각 전의 정상 거래)
    totals, donors = np.zeros((3, len(days))), np.zeros(len(days))
    for lag in LAGS:
        target = when + lag
        ok = usable(target)
        w, t = who[ok], target[ok]
        donors[ok] += 1
        totals[0, ok] += negatives.day(w, t)
        totals[1, ok] += everything.day(w, t)
        totals[2, ok] += negatives.between(w, t * DAY, t * DAY + clock[ok])
    has = donors > 0
    expected = totals[:, has] / donors[has]
    w, d = who[has], when[has]

    rng = np.random.default_rng(0)
    result = {
        "rows": len(df),
        "frauds": int(label.sum()),
        "entities": len(names),
        "fraud_days": len(days),
        "compared_days": int(has.sum()),
        "days_without_negatives": int((negatives.day(w, d) == 0).sum()),
        "negatives": ratio(w, negatives.day(w, d), expected[0], rng),
        "all": ratio(w, everything.day(w, d), expected[1], rng),
        "before": None
        if daily
        else ratio(w, negatives.between(w, d * DAY, d * DAY + clock[has]), expected[2], rng),
    }
    result["offsets"] = {}
    for offset in OFFSETS:
        # 앞뒤 날이 또 다른 사기 날이면 빼고, 그날과 같은 요일의 비교일로 맞춘다
        near = when + offset
        ok = usable(near)
        total, count = np.zeros(len(days)), np.zeros(len(days))
        for lag in LAGS:
            good = ok & usable(near + lag)
            total[good] += negatives.day(who[good], near[good] + lag)
            count[good] += 1
        keep = count > 0
        seen = negatives.day(who[keep], near[keep])
        result["offsets"][offset] = ratio(who[keep], seen, total[keep] / count[keep], rng)
    result["verdict"] = verdict(result)
    return result
