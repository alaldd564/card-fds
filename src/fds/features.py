"""SQL 피처를 계산하고 시간 순서로 데이터를 나눈다."""

from datetime import datetime

import duckdb
import pandas as pd

from fds.load import read_sql
from fds.paths import DB

CATEGORIES = [
    "entertainment",
    "food_dining",
    "gas_transport",
    "grocery_net",
    "grocery_pos",
    "health_fitness",
    "home",
    "kids_pets",
    "misc_net",
    "misc_pos",
    "personal_care",
    "shopping_net",
    "shopping_pos",
    "travel",
]
NUMERIC = [
    "amount",
    "hour",
    "weekday",
    "amount_vs_card",
    "amount_vs_category",
    "tx_count_1h",
    "tx_count_24h",
    "amount_sum_24h",
    "minutes_since_prev",
    "home_distance_km",
]
FEATURES = [*NUMERIC, "category"]

# [시작, 끝) 구간. 첫 달은 과거 이력이 부족해 학습에서 뺀다
SPLITS = {
    "train": (datetime(2024, 2, 1), datetime(2025, 7, 1)),
    "valid": (datetime(2025, 7, 1), datetime(2025, 10, 1)),
    "test": (datetime(2025, 10, 1), datetime(2026, 1, 1)),
}


def compute_features(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """transactions 테이블의 모든 거래에 피처를 붙인다."""
    return with_categories(con.execute(read_sql("features.sql")).df())


def with_categories(df: pd.DataFrame) -> pd.DataFrame:
    df["category"] = pd.Categorical(df["category"], categories=CATEGORIES)
    return df


def load_split(con: duckdb.DuckDBPyConnection, name: str) -> pd.DataFrame:
    start, end = SPLITS[name]
    df = con.execute(
        "SELECT * FROM features WHERE ts >= ? AND ts < ? ORDER BY ts, tx_id", [start, end]
    ).df()
    return with_categories(df)


def main() -> None:
    with duckdb.connect(str(DB)) as con:
        con.execute("CREATE OR REPLACE TABLE features AS " + read_sql("features.sql"))
        for name in SPLITS:
            df = load_split(con, name)
            print(
                f"{name}: {df.ts.min()} ~ {df.ts.max()}, "
                f"{len(df):,}건, 사기 {df.is_fraud.sum():,}건 ({df.is_fraud.mean():.3%})"
            )


if __name__ == "__main__":
    main()
