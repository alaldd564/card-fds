import numpy as np
import pandas as pd

from fds.baselines import rule_score
from fds.cost import CostAssumption
from fds.metrics import best_threshold, confusion_at, summarize

COST = CostAssumption(missed_fraud=10, false_alarm=1)


def test_best_threshold_matches_brute_force():
    rng = np.random.default_rng(0)
    for _ in range(50):
        y = rng.integers(0, 2, 40)
        y[0] = 1
        score = rng.integers(0, 8, 40) / 8  # 같은 점수가 많이 나오게 한다
        found = summarize(y, score, best_threshold(y, score, COST), COST)["total_cost"]
        candidates = [*np.unique(score), np.inf]
        assert found == min(summarize(y, score, t, COST)["total_cost"] for t in candidates)


def test_no_alarm_when_alarms_cost_more_than_they_save():
    y, score = np.array([0] * 50 + [1]), np.array([1.0] * 50 + [0.0])
    assert best_threshold(y, score, COST) == np.inf


def test_threshold_is_inclusive():
    cm = confusion_at(np.array([1, 0]), np.array([0.5, 0.4]), 0.5)
    assert (cm.tp, cm.fp, cm.fn, cm.tn) == (1, 0, 0, 1)


def test_rule_counts_matching_conditions():
    df = pd.DataFrame(
        {"hour": [23, 12, 3], "amount": [500, 10, 10], "amount_vs_card": [5, np.nan, 1]}
    )
    assert rule_score(df).tolist() == [3, 0, 1]
