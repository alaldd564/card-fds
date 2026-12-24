import numpy as np
import pandas as pd
from ranking import repair
from ranking_summary import CELLS, compare

SHIFT = pd.Timedelta(days=2556)


def test_repair_copies_a_quiet_week_and_keeps_the_published_clock():
    true_ts = pd.to_datetime(["2013-03-01 10:00", "2013-03-02 11:00", "2013-03-08 23:00"])
    df = pd.DataFrame(
        {
            "trans_num": ["a", "b", "c"],
            "entity_id": "card",
            "unix_time": true_ts.astype("datetime64[s]").astype("int64"),
            "event_time": true_ts + SHIFT,
            "is_fraud": [False, False, True],
        }
    )
    fixed = repair(df)
    added = fixed[~fixed["trans_num"].isin(df["trans_num"])]
    assert added["trans_num"].tolist() == ["a-repaired-7"]
    assert added["event_time"].iloc[0] == pd.Timestamp("2013-03-08 10:00") + SHIFT
    assert not added["is_fraud"].iloc[0]
    assert fixed["event_time"].is_monotonic_increasing


def test_compare_reports_how_much_the_gap_changed():
    first = {cell: np.full((2, 5), 0.9) for cell in CELLS}
    second = {cell: np.full((2, 5), 0.8) for cell in CELLS}
    second["repaired"] = np.full((2, 5), 0.95)
    row = compare(first, second)
    assert np.isclose(row["original"]["mean"], 0.1)
    assert np.isclose(row["repaired"]["mean"], -0.05)
    assert np.isclose(row["change"]["repaired"]["mean"], 0.15)
    assert np.isclose(row["change"]["original_to_repaired"]["mean"], 0)
