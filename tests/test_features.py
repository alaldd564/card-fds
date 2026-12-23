from datetime import datetime, timedelta

import duckdb
import pandas as pd
import pytest

from fds.features import FEATURES, SPLITS, compute_features

T0 = datetime(2025, 1, 1, 12, 0, 0)


def tx(tx_id, minutes, amount, card="C1", category="home"):
    return {
        "tx_id": tx_id,
        "card_id": card,
        "ts": T0 + timedelta(minutes=minutes),
        "amount": float(amount),
        "category": category,
        "merchant": "Shop",
        "home_lat": 37.0,
        "home_long": 127.0,
        "merch_lat": 38.0,
        "merch_long": 127.0,
        "is_fraud": 0,
    }


def features(rows):
    con = duckdb.connect()
    con.register("rows", pd.DataFrame(rows))
    con.execute("CREATE TABLE transactions AS SELECT * FROM rows")
    return compute_features(con).set_index("tx_id").sort_index()


def test_history_features_match_hand_calculation():
    df = features([tx("a", 0, 10), tx("b", 30, 30), tx("c", 120, 60)])
    c = df.loc["c"]
    assert c.tx_count_1h == 0
    assert c.tx_count_24h == 2
    assert c.amount_sum_24h == 40
    assert c.amount_vs_card == pytest.approx(60 / 20)
    assert c.minutes_since_prev == 90
    assert df.loc["b"].tx_count_1h == 1


def test_first_transaction_has_no_history():
    a = features([tx("a", 0, 10)]).loc["a"]
    assert a.tx_count_24h == 0
    assert pd.isna(a.amount_vs_card)
    assert pd.isna(a.minutes_since_prev)


def test_future_transactions_do_not_change_past_features():
    past = [tx("a", 0, 10), tx("b", 30, 30), tx("c", 120, 60)]
    future = [tx("d", 121, 9_999), tx("e", 500, 1)]
    before = features(past)
    after = features(past + future).loc[["a", "b", "c"]]
    pd.testing.assert_frame_equal(before[FEATURES], after[FEATURES])


def test_transactions_in_the_same_second_do_not_see_each_other():
    df = features([tx("a", 0, 10), tx("b", 0, 30)])
    assert df.tx_count_24h.tolist() == [0, 0]


def test_other_cards_are_not_mixed_in():
    df = features([tx("a", 0, 10, card="C1"), tx("b", 10, 30, card="C2")])
    assert df.loc["b"].tx_count_24h == 0


def test_distance_is_about_111km_per_degree():
    assert features([tx("a", 0, 10)]).loc["a"].home_distance_km == pytest.approx(111.2, abs=0.1)


def test_label_is_not_a_feature():
    assert not {"is_fraud", "card_id", "tx_id", "ts"} & set(FEATURES)


def test_splits_are_in_time_order_without_overlap():
    train, valid, test = SPLITS["train"], SPLITS["valid"], SPLITS["test"]
    assert train[0] < train[1] <= valid[0] < valid[1] <= test[0] < test[1]
