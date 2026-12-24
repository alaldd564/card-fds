"""검증 구간의 오경보와 놓친 사기를 유형별로 나눠 reports/errors.md에 저장한다."""

import json
from itertools import pairwise

import duckdb
import lightgbm as lgb
import pandas as pd

from fds.cost import CostAssumption
from fds.explain import CATEGORY_NAMES
from fds.features import FEATURES, load_split
from fds.metrics import best_threshold, summarize
from fds.paths import ARTIFACTS, DB, REPORTS


def table(df: pd.DataFrame) -> str:
    rows = [df.columns, ["---"] * len(df.columns), *df.astype(str).itertuples(index=False)]
    return "\n".join("| " + " | ".join(r) + " |" for r in rows)


def by_group(df: pd.DataFrame, key: pd.Series, name: str) -> pd.DataFrame:
    grouped = df.groupby(key, observed=True)
    out = pd.DataFrame(
        {
            "거래": grouped.size(),
            "사기": grouped["is_fraud"].sum(),
            "잡은 비율(%)": (100 * grouped["caught"].sum() / grouped["is_fraud"].sum()).round(1),
            "놓친 사기": grouped["missed"].sum(),
            "오경보": grouped["false_alarm"].sum(),
        }
    )
    return out.rename_axis(name).reset_index()


def calibration(df: pd.DataFrame, threshold: float) -> pd.DataFrame:
    """예측 확률이 비슷한 거래끼리 묶어 실제 사기 비율과 비교한다."""
    edges = [0, 0.001, threshold, 0.1, 0.5, 0.9, 0.99, 1]
    names = [f"{100 * low:.3g}~{100 * high:.3g}%" for low, high in pairwise(edges)]
    grouped = df.groupby(pd.cut(df["score"], edges, labels=names, right=False), observed=True)
    return (
        pd.DataFrame(
            {
                "거래": grouped.size(),
                "예측 평균(%)": (100 * grouped["score"].mean()).round(3),
                "실제 사기(%)": (100 * grouped["is_fraud"].mean()).round(3),
            }
        )
        .rename_axis("예측 확률")
        .reset_index()
    )


def follows_legit(df: pd.DataFrame) -> pd.Series:
    """같은 날 같은 카드의 정상 거래가 먼저 있었는지."""
    day = df["ts"].dt.normalize()
    first_legit = (
        df["ts"].where(df["is_fraud"].eq(0)).groupby([df["card_id"], day]).transform("min")
    )
    return first_legit < df["ts"]


def main() -> None:
    meta = json.loads((ARTIFACTS / "model.json").read_text(encoding="utf-8"))
    booster = lgb.Booster(model_file=ARTIFACTS / "model.txt")
    with duckdb.connect(str(DB), read_only=True) as con:
        df = load_split(con, "valid")
    df["score"] = booster.predict(df[FEATURES])
    alarm, fraud = df["score"] >= meta["threshold"], df["is_fraud"].eq(1)
    df["caught"], df["missed"] = alarm & fraud, ~alarm & fraud
    df["false_alarm"] = alarm & ~fraud

    night = df["hour"].ge(22) | df["hour"].lt(4)
    first = fraud & ~df[fraud].duplicated("card_id").reindex(df.index, fill_value=True)
    order = (
        pd.Series("정상", index=df.index).mask(fraud, "두 번째 이후 사기").mask(first, "첫 사기")
    )
    amount = pd.cut(df["amount"], [0, 50, 200, 500, float("inf")], right=False)
    amount = amount.cat.rename_categories(["$50 미만", "$50~200", "$200~500", "$500 이상"])

    y, score = df["is_fraud"].to_numpy(), df["score"].to_numpy()
    rows = []
    for missed in (50_000, 100_000, 300_000, 1_000_000):
        cost = CostAssumption(missed, 5_000)
        r = summarize(y, score, best_threshold(y, score, cost), cost)
        rows.append(
            {
                "놓친 사기 1건(원)": f"{missed:,}",
                "기준값": round(r["threshold"], 4),
                "재현율(%)": round(100 * r["recall"], 1),
                "정밀도(%)": round(100 * r["precision"], 1),
                "하루 평균 경보": round((r["tp"] + r["fp"]) / 92, 1),
            }
        )

    category = by_group(df, df["category"].astype(str).map(CATEGORY_NAMES), "업종")
    sections = {
        "비용 가정이 바뀌면 (오경보 5,000원 고정)": pd.DataFrame(rows),
        "금액": by_group(df, amount, "금액"),
        "시간대": by_group(df, night.map({True: "22시~4시", False: "4시~22시"}), "시간대"),
        "카드별 사기 순서": by_group(df[fraud], order[fraud], "순서").drop(columns="오경보"),
        "같은 날 정상 거래가 먼저 있었나": by_group(
            df[fraud],
            follows_legit(df)[fraud].map({True: "있었음", False: "없었음"}),
            "정상 거래",
        ).drop(columns="오경보"),
        "예측 확률과 실제 비율": calibration(df, meta["threshold"]),
        "업종": category.sort_values("오경보", ascending=False),
    }
    body = "\n\n".join(f"## {name}\n\n{table(d)}" for name, d in sections.items())
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "errors.md").write_text(
        "# 오경보와 놓친 사기 분석\n\n검증 구간 기준. "
        "`uv run python scripts/analyze_errors.py`가 만든 파일이다. 직접 고치지 않는다.\n\n"
        + body
        + "\n",
        encoding="utf-8",
    )
    print(body)


if __name__ == "__main__":
    main()
