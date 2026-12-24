"""부트스트랩에 쓰는 빠른 PR-AUC 계산이 scikit-learn과 같은지 확인한다."""

import numpy as np
import pytest
from published import Ranked
from sklearn.metrics import average_precision_score


def test_가중_PR_AUC는_scikit_learn과_같다():
    rng = np.random.default_rng(1)
    y = rng.random(2000) < 0.05
    score = np.round(rng.random(2000) + y * 0.4, 2)  # 같은 점수가 많이 나오게 한다
    weight = rng.integers(0, 4, size=2000)
    expected = average_precision_score(y, score, sample_weight=weight)
    assert Ranked(y, score).pr_auc(weight) == pytest.approx(expected)
