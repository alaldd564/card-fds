"""규칙을 넣고, 빼고, 보정하는 SQL이 뜻한 거래만 건드리는지 확인한다."""

import duckdb
import pytest
from worlds import FRAUD_DAYS, REMOVE, REPAIR, audit

ROWS = [
    # 카드 A: 12월 15일에 정상과 사기가 섞였다
    ("a1", "A", "2025-12-01 09:00", 10, 0),
    ("a2", "A", "2025-12-08 12:00", 20, 0),
    ("a3", "A", "2025-12-15 13:00", 30, 0),
    ("a4", "A", "2025-12-15 23:00", 900, 1),
    # 카드 B: 일주일 전에도 사기가 있어서 2주 전에서 옮겨 와야 한다
    ("b1", "B", "2025-12-01 08:00", 40, 0),
    ("b2", "B", "2025-12-08 23:30", 800, 1),
    ("b3", "B", "2025-12-15 23:30", 850, 1),
    ("b4", "B", "2025-12-15 07:00", 50, 0),
]


@pytest.fixture
def con():
    with duckdb.connect() as con:
        con.execute(
            "CREATE TABLE transactions "
            "(tx_id VARCHAR, card_id VARCHAR, ts TIMESTAMP, amount DOUBLE, is_fraud TINYINT)"
        )
        con.executemany("INSERT INTO transactions VALUES (?, ?, ?, ?, ?)", ROWS)
        con.execute(FRAUD_DAYS)
        yield con


def ids(con) -> set[str]:
    return {row[0] for row in con.execute("SELECT tx_id FROM transactions").fetchall()}


def test_원본_규칙은_사기가_난_날의_정상_거래만_지운다(con):
    con.execute(REMOVE)
    assert ids(con) == {"a1", "a2", "a4", "b1", "b2", "b3"}
    assert audit(con) == {"fraud_days": 3, "mixed_days": 0}


def test_보정은_사기가_없던_같은_요일의_거래를_옮겨_온다(con):
    con.execute(REMOVE)
    con.execute(REPAIR)
    added = con.execute(
        "SELECT tx_id, strftime(ts, '%m-%d %H:%M'), amount, is_fraud "
        "FROM transactions WHERE tx_id LIKE '%-repaired-%' ORDER BY ts"
    ).fetchall()
    # 12월 1일 거래는 두 날에 옮겨 오므로 거래 번호가 겹치지 않아야 한다
    assert added == [
        ("b1-repaired-7", "12-08 08:00", 40, 0),
        ("b1-repaired-14", "12-15 08:00", 40, 0),
        ("a2-repaired-7", "12-15 12:00", 20, 0),
    ]
