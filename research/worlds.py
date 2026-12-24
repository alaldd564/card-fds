"""같은 난수로 만든 두 세계를 비교한다.

removed: 원본 생성기처럼 사기가 난 날의 정상 거래를 지운 데이터
kept: 지우지 않은 데이터
repaired: removed만 가지고 지워진 날을 같은 카드의 이전 거래로 채운 데이터

생성기는 난수를 모두 뽑은 뒤에 정상 거래를 지운다. 그래서 removed는 kept의 부분집합이고,
두 데이터의 사기 거래는 완전히 같다.
"""

import subprocess
import sys
from pathlib import Path

import duckdb
import pandas as pd

from fds.features import compute_features
from fds.load import load
from fds.paths import ROOT

STUDY = ROOT / "data" / "study"
WORLDS = ("removed", "kept", "repaired")

FRAUD_DAYS = """
    CREATE OR REPLACE TEMP TABLE fraud_days AS
    SELECT DISTINCT card_id, CAST(ts AS DATE) AS day FROM transactions WHERE is_fraud = 1
"""
REMOVE = """
    DELETE FROM transactions t USING fraud_days f
    WHERE t.is_fraud = 0 AND t.card_id = f.card_id AND CAST(t.ts AS DATE) = f.day
"""
# 같은 요일인 7일, 14일, 21일, 28일 전 중에서 사기가 없었던 가장 가까운 날을 옮겨 온다
REPAIR = """
    INSERT INTO transactions
    WITH donors AS (
        SELECT f.card_id, f.day, min(k.lag) AS lag
        FROM fraud_days f
        CROSS JOIN (VALUES (7), (14), (21), (28)) k(lag)
        LEFT JOIN fraud_days busy ON busy.card_id = f.card_id AND busy.day = f.day - k.lag
        WHERE busy.day IS NULL
        GROUP BY ALL
    )
    SELECT t.* REPLACE (
        t.tx_id || '-repaired-' || d.lag AS tx_id,
        t.ts + to_days(CAST(d.lag AS INTEGER)) AS ts
    )
    FROM donors d
    JOIN transactions t ON t.card_id = d.card_id AND CAST(t.ts AS DATE) = d.day - d.lag
    WHERE t.is_fraud = 0
"""


def generate(seed: int) -> Path:
    raw = STUDY / f"raw_{seed}"
    if not raw.exists():
        command = [sys.executable, str(ROOT / "scripts" / "generate_data.py")]
        subprocess.run([*command, "--seed", str(seed), "--out", str(raw)], check=True)
    return raw


def audit(con: duckdb.DuckDBPyConnection) -> dict:
    """사기가 난 카드-일 중 정상 거래가 섞인 날의 비율."""
    return (
        con.execute("""
        SELECT count(*) AS fraud_days, count(*) FILTER (WHERE legit > 0) AS mixed_days
        FROM (
            SELECT card_id, CAST(ts AS DATE), count(*) FILTER (WHERE is_fraud = 0) AS legit
            FROM transactions GROUP BY ALL HAVING max(is_fraud) = 1
        )
    """)
        .df()
        .iloc[0]
        .to_dict()
    )


def build(seed: int) -> dict[str, pd.DataFrame]:
    cached = {w: STUDY / f"features_{seed}_{w}.parquet" for w in WORLDS}
    if not all(path.exists() for path in cached.values()):
        with duckdb.connect() as con:
            load(con, generate(seed))
            con.execute(FRAUD_DAYS)
            for world, sql in (("kept", None), ("removed", REMOVE), ("repaired", REPAIR)):
                if sql:
                    con.execute(sql)
                print(seed, world, audit(con), flush=True)
                compute_features(con).sort_values(["ts", "tx_id"]).to_parquet(cached[world])
    return {world: pd.read_parquet(path) for world, path in cached.items()}


if __name__ == "__main__":
    STUDY.mkdir(parents=True, exist_ok=True)
    for value in sys.argv[1:]:
        build(int(value))
