import numpy as np
import pandas as pd
import pytest
from audit import audit

START = pd.Timestamp("2024-01-01")


def legit(entities: int = 60, days: int = 120, per_day: int = 4) -> pd.DataFrame:
    rng = np.random.default_rng(1)
    entity = np.repeat(np.arange(entities), days * per_day)
    day = np.tile(np.repeat(np.arange(days), per_day), entities)
    second = rng.integers(86_400, size=len(entity))
    ts = START + pd.to_timedelta(day * 86_400 + second, unit="s")
    return pd.DataFrame({"entity": entity, "ts": ts, "label": 0, "day": day})


def fraud(entities: int = 60, day: int = 60, per_day: int = 3) -> pd.DataFrame:
    entity = np.repeat(np.arange(entities), per_day)
    ts = START + pd.Timedelta(days=day, hours=22)
    return pd.DataFrame({"entity": entity, "ts": ts, "label": 1, "day": day})


def test_erased_days_are_found():
    base = legit()
    result = audit(pd.concat([base[base["day"] != 60], fraud()]))
    assert result["negatives"]["ratio"] == 0
    assert result["days_without_negatives"] == result["compared_days"] == 60
    assert result["verdict"] == "지움"
    assert result["offsets"][-1]["ratio"] == pytest.approx(1)


def test_added_frauds_are_not_erasure():
    result = audit(pd.concat([legit(), fraud()]))
    assert result["negatives"]["ratio"] == pytest.approx(1)
    assert result["all"]["ratio"] == pytest.approx(7 / 4)
    assert result["verdict"] == "끼워 넣음"


def test_relabelled_transactions_keep_the_total():
    df = legit().sort_values(["entity", "ts"], ignore_index=True)
    last_two = df[df["day"] == 60].groupby("entity").tail(2).index
    df.loc[last_two, "label"] = 1
    result = audit(df)
    assert result["negatives"]["ratio"] == pytest.approx(0.5)
    assert result["all"]["ratio"] == pytest.approx(1)
    assert result["verdict"] == "바꿔 붙임"


def test_card_block_after_fraud_is_not_erasure():
    """사기 뒤에 카드가 정지되어 정상 거래가 끊겨도, 앞의 거래는 남아 있다."""
    df = legit()
    noon = START + pd.Timedelta(days=60, hours=12)
    frauds = fraud(per_day=1).assign(ts=noon)
    blocked = (df["day"] == 60) & (df["ts"] > noon)
    result = audit(pd.concat([df[~blocked], frauds]))
    assert result["negatives"]["high"] < 0.7
    assert result["before"]["low"] > 0.7
    assert result["verdict"] != "지움"


def test_daily_data_is_never_called_erased():
    base = legit()
    result = audit(pd.concat([base[base["day"] != 60], fraud()]), daily=True)
    assert result["before"] is None
    assert result["verdict"] != "지움"


def test_single_use_entities_cannot_be_audited():
    df = legit(entities=1)
    df["entity"] = np.arange(len(df))
    df["label"] = (df.index % 50 == 0).astype(int)
    assert audit(df)["verdict"] == "감사할 수 없음"


def test_a_few_repeated_entities_do_not_decide():
    """거의 모든 계정이 한 번만 나오면, 우연히 두 번 나온 몇 계정으로 판정하지 않는다."""
    single = legit(entities=1, per_day=10)
    single["entity"] = np.arange(len(single)) + 1000
    single["label"] = 1
    base = legit(entities=5)
    result = audit(pd.concat([single, base[base["day"] != 60], fraud(entities=5)]))
    assert result["negatives"]["ratio"] == 0
    assert result["verdict"] == "감사할 수 없음"
