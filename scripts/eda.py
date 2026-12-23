"""적재한 데이터를 살펴보고 reports/eda.md와 그래프를 만든다."""

import logging

import duckdb
import pandas as pd

from fds.charts import BLUE, plt
from fds.paths import DB, REPORTS

logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

HOURLY = """
    SELECT hour(ts) AS 시, count(*) AS 거래, sum(is_fraud)::INT AS 사기,
           round(100 * avg(is_fraud), 2) AS "사기 비율(%)"
    FROM transactions GROUP BY 1 ORDER BY 1"""
CATEGORY = """
    SELECT category AS 업종, count(*) AS 거래,
           round(100 * avg(is_fraud), 2) AS "사기 비율(%)",
           round(median(amount) FILTER (is_fraud = 0), 1) AS "정상 중앙값($)",
           round(quantile_cont(amount, 0.95) FILTER (is_fraud = 0), 1) AS "정상 상위 5%($)",
           round(median(amount) FILTER (is_fraud = 1), 1) AS "사기 중앙값($)"
    FROM transactions GROUP BY 1 ORDER BY 3 DESC"""
SUMMARY = """
    SELECT count(*) AS 거래, sum(is_fraud)::INT AS 사기,
           round(100 * avg(is_fraud), 3) AS "사기 비율(%)", count(DISTINCT card_id) AS 카드,
           min(ts)::DATE AS 시작, max(ts)::DATE AS 끝
    FROM transactions"""
MIXED_DAYS = """
    WITH days AS (
        SELECT card_id, ts::DATE AS d, sum(is_fraud) AS fraud, count(*) AS n
        FROM transactions GROUP BY 1, 2
    )
    SELECT count(*), count(*) FILTER (fraud < n) FROM days WHERE fraud > 0"""

MISSING_MONTHS = """
    WITH seen AS (SELECT DISTINCT date_trunc('month', ts) AS m, category FROM transactions)
    SELECT count(DISTINCT m) * count(DISTINCT category) - count(*) FROM seen"""


def table(df: pd.DataFrame) -> str:
    rows = [df.columns, ["---"] * len(df.columns), *df.astype(str).itertuples(index=False)]
    return "\n".join("| " + " | ".join(r) + " |" for r in rows)


def hourly_chart(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8, 3.4))
    ax.bar(df["시"], df["사기 비율(%)"], width=0.72, color=BLUE)
    ax.set_title("사기는 밤 10시부터 새벽 4시 전에 몰려 있다")
    ax.set_xlabel("거래 시각(시)")
    ax.set_ylabel("사기 비율(%)")
    ax.set_xticks(range(0, 24, 2))
    ax.yaxis.grid(True, linewidth=0.8)
    ax.set_axisbelow(True)
    peak = df.loc[df["사기 비율(%)"].idxmax()]
    ax.annotate(
        f"{peak['사기 비율(%)']:.2f}%",
        (peak["시"], peak["사기 비율(%)"]),
        xytext=(0, 4),
        textcoords="offset points",
        ha="center",
    )
    fig.tight_layout()
    fig.savefig(REPORTS / "eda_hourly.png")
    plt.close(fig)


def main() -> None:
    REPORTS.mkdir(exist_ok=True)
    with duckdb.connect(str(DB), read_only=True) as con:
        summary, hourly, category = (con.sql(q).df() for q in (SUMMARY, HOURLY, CATEGORY))
        summary["시작"], summary["끝"] = summary["시작"].dt.date, summary["끝"].dt.date
        missing = con.execute(MISSING_MONTHS).fetchone()[0]
        fraud_days, mixed_days = con.execute(MIXED_DAYS).fetchone()
    hourly_chart(hourly)
    (REPORTS / "eda.md").write_text(
        f"""# EDA 리포트

`uv run python scripts/eda.py`가 만든 파일이다. 직접 고치지 않는다.

## 전체

{table(summary)}

## 시간대

![시간대별 사기 비율](eda_hourly.png)

{table(hourly)}

## 업종과 금액

{table(category)}

거래가 한 건도 없는 월-업종 조합은 {missing}개다. 0이 아니면 업종이 특정 기간에 몰려 있다는 뜻이다.

## 카드별 하루

사기가 일어난 카드-일은 {fraud_days:,}일이고, 그중 정상 거래가 섞인 날은 {mixed_days:,}일이다.
""",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
