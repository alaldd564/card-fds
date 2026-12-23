import pytest

from fds.cost import ConfusionMatrix, CostAssumption, evaluate

# 손으로 확인하기 쉬운 작은 예: 거래 1,000건, 사기 10건 중 6건을 잡고 정상 20건에 경보
CM = ConfusionMatrix(tp=6, fp=20, fn=4, tn=970)
COST = CostAssumption(missed_fraud=100_000, false_alarm=1_000)


def test_total_cost_adds_missed_fraud_and_false_alarms():
    # 4 * 100,000 + 20 * 1,000
    assert evaluate(CM, COST).total_cost == 420_000


def test_rates_match_hand_calculation():
    result = evaluate(CM, COST)
    assert result.precision == pytest.approx(6 / 26)
    assert result.recall == pytest.approx(6 / 10)
    assert result.false_alarm_rate == pytest.approx(20 / 990)


def test_accuracy_looks_good_even_when_every_fraud_is_missed():
    result = evaluate(ConfusionMatrix(tp=0, fp=0, fn=10, tn=990), COST)
    assert result.accuracy == pytest.approx(0.99)
    assert result.recall == 0
    assert result.total_cost == 1_000_000


def test_undefined_rates_are_none_not_zero():
    # 경보가 없으면 정밀도를, 사기가 없으면 재현율을 계산할 수 없다
    result = evaluate(ConfusionMatrix(tp=0, fp=0, fn=0, tn=5), COST)
    assert result.precision is None
    assert result.recall is None


def test_negative_counts_and_empty_data_are_rejected():
    with pytest.raises(ValueError):
        ConfusionMatrix(tp=-1, fp=0, fn=0, tn=1)
    with pytest.raises(ValueError):
        ConfusionMatrix(tp=0, fp=0, fn=0, tn=0)


def test_negative_cost_is_rejected():
    with pytest.raises(ValueError):
        CostAssumption(missed_fraud=-1, false_alarm=1)


def test_cheaper_model_can_have_lower_recall():
    # docs/problem-definition.md의 모델 A와 B
    cost = CostAssumption(missed_fraud=300_000, false_alarm=5_000)
    a = evaluate(ConfusionMatrix(tp=80, fp=999, fn=20, tn=98_901), cost)
    b = evaluate(ConfusionMatrix(tp=90, fp=2_997, fn=10, tn=96_903), cost)
    assert a.total_cost == 10_995_000
    assert b.total_cost == 17_985_000
    assert a.recall < b.recall
    assert a.precision == pytest.approx(0.074, abs=0.001)
