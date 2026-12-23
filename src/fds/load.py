"""원본 CSV를 DuckDB에 적재하고 데이터 품질을 검사한다."""

from importlib.resources import files
from pathlib import Path

import duckdb

from fds.paths import DB, RAW

CHECKS = {
    "빈 테이블": "SELECT count(*) = 0 FROM transactions",
    "중복 거래 번호": "SELECT count(*) <> count(DISTINCT tx_id) FROM transactions",
    "결측값": """SELECT count(*) > 0 FROM transactions
        WHERE tx_id IS NULL OR card_id IS NULL OR ts IS NULL OR amount IS NULL
           OR category IS NULL OR merchant IS NULL OR home_lat IS NULL OR home_long IS NULL
           OR merch_lat IS NULL OR merch_long IS NULL OR is_fraud IS NULL""",
    "0 이하 금액": "SELECT count(*) > 0 FROM transactions WHERE amount <= 0",
    "0과 1이 아닌 라벨": "SELECT count(*) > 0 FROM transactions WHERE is_fraud NOT IN (0, 1)",
}


def read_sql(name: str) -> str:
    return files("fds.sql").joinpath(name).read_text(encoding="utf-8")


def load(con: duckdb.DuckDBPyConnection, raw_dir: Path) -> int:
    con.execute(read_sql("load.sql"), {"raw_glob": str(raw_dir / "tx_*.csv")})
    failed = [name for name, sql in CHECKS.items() if con.execute(sql).fetchone()[0]]
    if failed:
        raise ValueError("데이터 검사 실패: " + ", ".join(failed))
    return con.execute("SELECT count(*) FROM transactions").fetchone()[0]


def main() -> None:
    DB.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(DB)) as con:
        print(f"적재 완료: {load(con, RAW):,}건")


if __name__ == "__main__":
    main()
