from pathlib import Path

import duckdb
import pandas as pd

HOME = Path(__file__).resolve().parent
CATEGORIES = [
    "entertainment", "food_dining", "gas_transport", "grocery_net", "grocery_pos",
    "health_fitness", "home", "kids_pets", "misc_net", "misc_pos",
    "personal_care", "shopping_net", "shopping_pos", "travel",
]
FEATURES = [
    "amount", "hour", "weekday", "category", "amount_vs_card", "amount_vs_category",
    "tx_count_1h", "tx_count_24h", "amount_sum_24h", "minutes_since_prev",
]
SPLITS = {
    "train": ("2024-02-01", "2025-05-01"),
    "stop":  ("2025-05-01", "2025-07-01"),
    "valid": ("2025-07-01", "2025-10-01"),
    "test":  ("2025-10-01", "2026-01-01"),
}

def add_features(con):
    sql = (HOME / "features.sql").read_text(encoding="utf-8")
    df = con.execute(sql).df().sort_values(["ts", "tx_id"], ignore_index=True)
    df["category"] = pd.Categorical(df["category"], categories=CATEGORIES)
    return df

def split(df, name):
    start, end = SPLITS[name]
    return df[(df["ts"] >= start) & (df["ts"] < end)]

if __name__ == "__main__":
    con = duckdb.connect("fds.duckdb")
    df = add_features(con)
    df.to_parquet("features.parquet")
    for name in SPLITS:
        part = split(df, name)
        print(name, f"{len(part):,}건, 사기 {part['is_fraud'].sum():,}건")
