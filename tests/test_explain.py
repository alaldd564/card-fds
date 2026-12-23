import json

import lightgbm as lgb
import numpy as np
import pandas as pd
import pytest

from fds.explain import CATEGORY_NAMES, describe, top_reasons
from fds.features import CATEGORIES, FEATURES
from fds.paths import ARTIFACTS

ROW = pd.Series(
    {
        "amount": 1234.5,
        "hour": 2,
        "weekday": 7,
        "amount_vs_card": 14.26,
        "amount_vs_category": np.nan,
        "tx_count_1h": 3,
        "tx_count_24h": 5,
        "amount_sum_24h": 900.0,
        "minutes_since_prev": 0.5,
        "home_distance_km": 80.4,
        "category": "shopping_net",
    }
)


@pytest.mark.parametrize(
    ("name", "text"),
    [
        ("amount", "거래 금액 $1,234.50"),
        ("weekday", "일요일 거래"),
        ("amount_vs_card", "이 카드의 최근 30일 평균 금액의 14.3배"),
        ("amount_vs_category", "최근 90일 동안 이 업종을 쓴 적이 없음"),
        ("minutes_since_prev", "직전 거래 후 1분도 지나지 않아 다시 거래"),
        ("category", "온라인 쇼핑 업종 거래"),
    ],
)
def test_describe(name, text):
    assert describe(name, ROW) == text


def test_every_feature_and_category_has_a_description():
    assert all(describe(name, ROW) for name in FEATURES)
    assert set(CATEGORY_NAMES) == set(CATEGORIES)


def test_saved_model_scores_suspicious_transaction_higher_and_ranks_reasons():
    booster = lgb.Booster(model_file=ARTIFACTS / "model.txt")
    normal = {**ROW, "amount": 9.0, "hour": 14, "amount_vs_card": 0.1, "amount_sum_24h": 60.0}
    rows = pd.DataFrame([ROW.to_dict(), normal])
    rows["category"] = pd.Categorical(rows["category"], categories=CATEGORIES)
    threshold = json.loads((ARTIFACTS / "model.json").read_text())["threshold"]
    suspicious_score, normal_score = booster.predict(rows[FEATURES])
    assert suspicious_score >= threshold > normal_score
    reasons = top_reasons(booster, rows)[0]
    assert 1 <= len(reasons) <= 3
    values = [r["contribution"] for r in reasons]
    assert values == sorted(values, reverse=True) and min(values) > 0
