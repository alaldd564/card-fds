import numpy as np
import pandas as pd
import pytest

from fds.monitoring import card_counts, judge, psi, reset_saving, review


def transactions(n=6000, seed=0, false_score=0.0):
    rng = np.random.default_rng(seed)
    fraud = np.arange(n) % 20 == 0
    return pd.DataFrame(
        {
            "card_id": np.arange(n) % 100,
            "ts": pd.Timestamp("2025-07-01") + pd.to_timedelta(np.arange(n) % 30, unit="D"),
            "is_fraud": fraud.astype(int),
            "score": np.where(fraud, 0.9, np.where(rng.random(n) < 0.05, 0.3, false_score)),
            "amount": rng.normal(100, 10, n),
        }
    )


def test_psi_is_zero_for_same_data_and_grows_with_shift():
    a = pd.Series(np.random.default_rng(0).normal(size=5000))
    assert psi(a, a) == 0
    assert 0 < psi(a, a + 0.1) < 0.1 < 0.25 < psi(a, a + 1)


def test_psi_matches_hand_calculation():
    before = pd.Series([0] * 50 + [1] * 50)
    after = pd.Series([0] * 80 + [1] * 20)
    expected = 0.3 * np.log(0.8 / 0.5) + (-0.3) * np.log(0.2 / 0.5)
    assert psi(before, after) == pytest.approx(expected, abs=0.001)


def test_psi_sees_new_blanks_and_categories():
    a = pd.Series(np.arange(1000.0))
    assert psi(a, a.where(a > 300)) > 0.25
    kinds = pd.CategoricalDtype(["a", "b"])
    before = pd.Series(["a"] * 90 + ["b"] * 10, dtype=kinds)
    assert psi(before, before[::-1]) == 0
    assert psi(before, pd.Series(["a"] * 10 + ["b"] * 90, dtype=kinds)) > 0.25


def test_card_counts():
    df = pd.DataFrame(
        {"card_id": [1, 1, 1, 2], "score": [0.5, 0.5, 0.1, 0.1], "is_fraud": [1, 0, 1, 0]}
    )
    assert card_counts(df, 0.5).to_numpy().tolist() == [[1, 1, 1], [0, 0, 0]]


def test_reset_saves_only_when_threshold_is_wrong():
    df = transactions()
    good = reset_saving(df, 0.9)
    assert good == {"saving": 0, "low": 0, "high": 0}
    bad = reset_saving(df, 0.3)  # 0.3점짜리 정상 거래가 모두 경보가 된다
    assert bad["saving"] == 5000 * ((df["score"] == 0.3).sum())
    assert bad["low"] > 0


def test_judge_needs_the_whole_interval():
    before = {"precision": 0.5, "recall": 0.9}
    calm = judge(0.05, 0.51, 0.95, before, 0)
    assert calm == {"input": "비슷함", "worse": [], "reset": False}
    assert judge(0.1, 0.49, 0.95, before, 1) == {
        "input": "지켜봄",
        "worse": ["정밀도"],
        "reset": True,
    }
    assert judge(0.25, 0.51, 0.89, before, 0)["worse"] == ["재현율"]


def test_review_separates_fraud_rate_from_model_change():
    before = transactions()
    # 정상 거래만 두 배로 늘린다. 모델은 그대로인데 정밀도는 떨어진다
    legit = before[before["is_fraud"].eq(0)]
    after = pd.concat([before, legit], ignore_index=True)
    result = review(before, after, 0.3, ["amount"])
    assert result["precision"] < review(before, before, 0.3, ["amount"])["precision"]
    assert result["precision"] == pytest.approx(result["precision_if_only_rate_changed"])
    assert result["recall"] == 1
