import duckdb
import pytest

from fds.load import load

HEADER = (
    "ssn|cc_num|first|last|gender|street|city|state|zip|lat|long|city_pop|job|dob|acct_num|profile|"
    "trans_num|trans_date|trans_time|unix_time|category|amt|is_fraud|merchant|merch_lat|merch_long"
)


def row(tx, day="2025-01-01", amount="10.00", card="111"):
    return (
        f"000|{card}|A|B|F|S|City|TX|1|30.0|-96.0|100|job|1990-01-01|1|p|"
        f"{tx}|{day}|01:02:03|0|home|{amount}|0|fraud_Shop|30.1|-96.1"
    )


def write(path, *rows):
    (path / "tx_a.csv").write_text("\n".join([HEADER, *rows]) + "\n")
    return path


def test_load_is_repeatable_and_drops_personal_data(tmp_path):
    raw = write(tmp_path, row("t1"), row("t2", card="222"))
    con = duckdb.connect()
    assert load(con, raw) == 2
    assert load(con, raw) == 2
    columns = {c[0] for c in con.execute("DESCRIBE transactions").fetchall()}
    assert not columns & {"ssn", "cc_num", "first", "last", "gender", "dob", "street"}


def test_generator_merchant_prefix_is_removed(tmp_path):
    con = duckdb.connect()
    load(con, write(tmp_path, row("t1")))
    assert con.execute("SELECT merchant FROM transactions").fetchone()[0] == "Shop"


def test_rows_after_period_are_cut(tmp_path):
    con = duckdb.connect()
    assert load(con, write(tmp_path, row("t1"), row("t2", day="2026-01-01"))) == 1


@pytest.mark.parametrize(
    ("rows", "message"),
    [((row("t1"), row("t1")), "중복"), ((row("t1", amount="0"),), "금액")],
)
def test_bad_data_stops_loading(tmp_path, rows, message):
    with pytest.raises(ValueError, match=message):
        load(duckdb.connect(), write(tmp_path, *rows))
