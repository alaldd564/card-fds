"""API와 화면에서 쓸 작은 거래 표본을 artifacts/demo.parquet으로 만든다.

테스트 구간 마지막 2주의 카드 40장이다. 화면에서 볼 경보가 있도록 사기를 당한 카드를
실제 비율보다 많이 넣었다. 그래서 이 표본으로 성능을 계산하면 안 된다.
"""

import duckdb

from fds.paths import ARTIFACTS, DB

SQL = """
WITH recent AS (
    SELECT card_id, max(is_fraud) AS fraud
    FROM transactions WHERE ts >= TIMESTAMP '2025-12-18' GROUP BY 1
),
picked AS (
    SELECT card_id FROM recent
    QUALIFY row_number() OVER (PARTITION BY fraud ORDER BY hash(card_id)) <= if(fraud = 1, 10, 30)
)
SELECT * EXCLUDE (is_fraud) FROM transactions
WHERE card_id IN (SELECT card_id FROM picked)
  -- 가장 긴 피처가 과거 90일을 보므로 그만큼 앞의 이력도 넣는다
  AND ts >= TIMESTAMP '2025-09-18'
ORDER BY ts, tx_id
"""


def main() -> None:
    path = ARTIFACTS / "demo.parquet"
    with duckdb.connect(str(DB), read_only=True) as con:
        con.execute(f"COPY ({SQL}) TO '{path}' (FORMAT parquet, COMPRESSION zstd)")
        count, cards = con.execute(
            f"SELECT count(*), count(DISTINCT card_id) FROM '{path}'"
        ).fetchone()
    print(f"{path.name}: {count:,}건, 카드 {cards}장, {path.stat().st_size / 1024:.0f}KB")


if __name__ == "__main__":
    main()
