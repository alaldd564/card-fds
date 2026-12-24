"""월별로 입력 변화, 성적, 기준값 조정 효과를 확인해 reports/monitoring.md와 그래프에 저장한다."""

# ruff: noqa: E501
import json

import duckdb
import lightgbm as lgb
import pandas as pd

from fds.charts import BLUE, INK, MUTED, ORANGE, plt
from fds.features import FEATURES, load_split
from fds.monitoring import PSI_SHIFT, PSI_WATCH, review
from fds.paths import ARTIFACTS, DB, REPORTS

NAMES = {
    "amount": "금액",
    "category": "업종",
    "hour": "시간대",
    "weekday": "요일",
    "amount_vs_card": "카드 평균 대비 금액",
    "amount_vs_category": "업종 평균 대비 금액",
    "tx_count_1h": "1시간 거래 수",
    "tx_count_24h": "24시간 거래 수",
    "amount_sum_24h": "24시간 사용액",
    "minutes_since_prev": "직전 거래와의 간격",
    "home_distance_km": "집과의 거리",
}


def percent(value: float) -> str:
    return f"{100 * value:.1f}"


def won(value: float) -> str:
    return f"{value / 10_000:,.0f}만 원"


def table(rows: list[dict]) -> str:
    lines = [list(rows[0]), ["---"] * len(rows[0]), *(r.values() for r in rows)]
    return "\n".join("| " + " | ".join(map(str, line)) + " |" for line in lines)


def by_velocity(reference: pd.DataFrame, current: pd.DataFrame, threshold: float) -> dict:
    """24시간 거래 수별 오경보율은 그대로이고 구성만 바뀌었다면 오경보율이 얼마였을지."""
    edges = [-1, 1, 3, 5, 8, 12, float("inf")]
    rates, shares = [], []
    for df in (reference, current):
        legit = df[df["is_fraud"].eq(0)]
        band = pd.cut(legit["tx_count_24h"], edges)
        rates.append(legit["score"].ge(threshold).groupby(band, observed=False).mean())
        shares.append(band.value_counts(normalize=True, sort=False))
    return {
        "reference": float((rates[0] * shares[0]).sum()),
        "mix_only": float((rates[0] * shares[1]).sum()),
        "actual": float((rates[1] * shares[1]).sum()),
    }


def draw(months: dict, reference: dict) -> None:
    names = [f"{int(m[-2:])}월" for m in months]
    results = list(months.values())
    x = range(len(names))
    fig, axes = plt.subplots(3, 1, figsize=(7, 8), sharex=True, layout="constrained")
    for ax in axes:
        ax.grid(axis="y")
        ax.set_axisbelow(True)
        ax.spines["left"].set_visible(False)
        ax.tick_params(length=0)

    shifts = [max(r["psi"].values()) for r in results]
    axes[0].bar(x, shifts, width=0.5, color=BLUE)
    axes[0].axhline(PSI_SHIFT, color=MUTED, lw=1, ls="--")
    axes[0].text(-0.4, PSI_SHIFT + 0.01, f"{PSI_SHIFT} 이상이면 변함", color=MUTED, fontsize=9)
    axes[0].set_title("가장 많이 달라진 입력의 변화 크기(PSI)")

    precision = [100 * r["precision"] for r in results]
    spread = [
        [p - 100 * r["precision_95"][0] for p, r in zip(precision, results, strict=True)],
        [100 * r["precision_95"][1] - p for p, r in zip(precision, results, strict=True)],
    ]
    axes[1].errorbar(x, precision, yerr=spread, fmt="none", ecolor="#b9d4f3", elinewidth=6)
    axes[1].plot(x, precision, color=BLUE, lw=2, marker="o", ms=8)
    axes[1].axhline(100 * reference["precision"], color=MUTED, lw=1, ls="--")
    axes[1].set_ylim(0, 80)
    axes[1].set_title("경보 중 실제 사기의 비율(%), 막대는 95% 구간, 점선은 7~9월 전체")

    fraud = [r["caught_per_day"] for r in results]
    false = [r["alerts_per_day"] - r["caught_per_day"] for r in results]
    axes[2].bar(x, fraud, width=0.5, color=BLUE, edgecolor="white", label="사기")
    axes[2].bar(x, false, width=0.5, bottom=fraud, color=ORANGE, edgecolor="white", label="정상")
    for i, total in enumerate(a + b for a, b in zip(fraud, false, strict=True)):
        axes[2].text(i, total + 0.8, f"{total:.0f}", ha="center", color=INK, fontsize=9)
    axes[2].set_ylim(0, 54)
    axes[2].legend(frameon=False, ncols=2, loc="upper left")
    axes[2].set_title("하루 경보 수")
    axes[2].set_xticks(x, names)
    fig.savefig(REPORTS / "monitoring.png")


def main() -> None:
    meta = json.loads((ARTIFACTS / "model.json").read_text(encoding="utf-8"))
    booster = lgb.Booster(model_file=ARTIFACTS / "model.txt")
    threshold = meta["threshold"]
    with duckdb.connect(str(DB), read_only=True) as con:
        valid, test = load_split(con, "valid"), load_split(con, "test")
    for df in (valid, test):
        df["score"] = booster.predict(df[FEATURES])

    whole = review(valid, valid, threshold, FEATURES)
    months = {
        str(month): review(valid, group, threshold, FEATURES)
        for df in (valid, test)
        for month, group in df.groupby(df["ts"].dt.to_period("M"))
    }
    last = list(months)[-1]
    mix = by_velocity(valid, test[test["ts"].dt.to_period("M").eq(last)], threshold)

    inputs, scores, resets = [], [], []
    for month, r in months.items():
        verdict = r["verdict"]
        top = sorted(r["psi"], key=r["psi"].get, reverse=True)[:3]
        inputs.append(
            {
                "월": month,
                "입력": verdict["input"],
                "많이 달라진 변수(PSI)": ", ".join(f"{NAMES[f]} {r['psi'][f]:.2f}" for f in top),
            }
        )
        scores.append(
            {
                "월": month,
                "거래": f"{r['transactions']:,}",
                "사기": r["frauds"],
                "하루 경보": f"{r['alerts_per_day']:.1f}",
                "정밀도(%)": f"{percent(r['precision'])} "
                f"[{percent(r['precision_95'][0])}, {percent(r['precision_95'][1])}]",
                "재현율(%)": f"{percent(r['recall'])} "
                f"[{percent(r['recall_95'][0])}, {percent(r['recall_95'][1])}]",
                "오경보율(%)": f"{100 * r['false_alarm_rate']:.2f}",
                "나빠진 것": ", ".join(verdict["worse"]) or "없음",
            }
        )
        reset = r["reset"]
        resets.append(
            {
                "월": month,
                "지금 비용": won(r["cost"]),
                "다시 정하면 줄어드는 비용": f"{won(reset['saving'])} "
                f"[{won(reset['low'])}, {won(reset['high'])}]",
                "판단": "기준값 재검토" if verdict["reset"] else "그대로",
            }
        )

    end = months[last]
    text = f"""# 월별 모니터링

`scripts/monitor.py`가 만든다. 검증 구간(2025년 7~9월)을 기준으로 삼고, 배포한 모델과 기준값 {threshold:.4f}을 그대로 둔 채 달마다 비교했다. 7~9월은 기준에 들어 있는 달이라 비슷하게 나오는 것이 당연하고, 새로운 정보는 10~12월에 있다. 대괄호는 카드를 다시 뽑아 구한 95% 구간이다.

![월별 입력 변화, 정밀도, 하루 경보 수](monitoring.png)

## 1. 입력이 달라졌나

라벨이 없어도 바로 볼 수 있다. PSI가 {PSI_WATCH} 이상이면 지켜보고 {PSI_SHIFT} 이상이면 변했다고 본다. 이 경계는 신용평가에서 흔히 쓰는 관례이고 이 데이터로 맞추지 않았다.

{table(inputs)}

## 2. 성적이 나빠졌나

사기가 확인된 뒤에야 볼 수 있다. 95% 구간 전체가 7~9월 값(정밀도 {percent(whole["precision"])}%, 재현율 {percent(whole["recall"])}%)보다 낮으면 나빠졌다고 본다.

{table(scores)}

## 3. 기준값을 다시 정할까

그 달의 카드를 다섯 묶음으로 나눠, 네 묶음에서 정한 기준값을 나머지 묶음에서 평가했다. 줄어드는 비용의 95% 구간이 0보다 크면 재검토한다. 음수는 다시 정하면 오히려 손해라는 뜻이다.

{table(resets)}

## {last} 정밀도가 떨어진 이유

- 정밀도는 {percent(whole["precision"])}%에서 {percent(end["precision"])}%가 됐다. 재현율과 오경보율이 그대로이고 사기 비율만 줄었다면 {percent(end["precision_if_only_rate_changed"])}%였을 것이다.
- 나머지는 오경보율이 {100 * mix["reference"]:.2f}%에서 {100 * mix["actual"]:.2f}%로 오른 탓이다. 24시간 거래 수별 오경보율은 그대로이고 거래가 잦은 카드만 늘었다고 가정하면 {100 * mix["mix_only"]:.2f}%가 된다.
- 잡은 사기의 비율은 {percent(end["recall"])}%로, 나빠졌다고 볼 근거가 없다.

## 주의

- 비용은 이 프로젝트에서 정한 가정(놓친 사기 30만 원, 오경보 5천 원)을 따른다.
- 3번은 그 달의 라벨을 모두 안 뒤에 계산한 값이다. 실제로는 사기 신고가 늦게 들어오므로 그 달 안에 이만큼 줄일 수는 없다.
- 여섯 달을 한꺼번에 봤으므로 구간이 0을 조금 넘는 정도로는 확실하다고 할 수 없다.
- 10~12월은 최종 테스트 구간이다. 여기에 맞춰 배포한 기준값을 바꾸지 않았다.
"""
    (REPORTS / "monitoring.md").write_text(text, encoding="utf-8")
    payload = {"threshold": threshold, "reference": whole, "months": months, "mix": mix}
    (REPORTS / "monitoring.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    draw(months, whole)
    print(text)


if __name__ == "__main__":
    main()
