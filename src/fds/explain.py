"""모델이 위험을 높게 본 이유를 심사 담당자가 읽을 문장으로 바꾼다."""

import lightgbm as lgb
import pandas as pd

from fds.features import FEATURES

CATEGORY_NAMES = {
    "entertainment": "여가",
    "food_dining": "외식",
    "gas_transport": "주유·교통",
    "grocery_net": "온라인 장보기",
    "grocery_pos": "매장 장보기",
    "health_fitness": "건강·운동",
    "home": "생활용품",
    "kids_pets": "육아·반려동물",
    "misc_net": "기타 온라인",
    "misc_pos": "기타 매장",
    "personal_care": "개인관리",
    "shopping_net": "온라인 쇼핑",
    "shopping_pos": "매장 쇼핑",
    "travel": "여행",
}
WEEKDAYS = "월화수목금토일"


def _elapsed(minutes: float) -> str:
    if minutes < 1:
        return "1분도 지나지 않아"
    if minutes < 60:
        return f"{minutes:.0f}분 만에"
    if minutes < 60 * 24:
        return f"{minutes / 60:.0f}시간 만에"
    return f"{minutes / 60 / 24:.0f}일 만에"


def describe(name: str, row: pd.Series) -> str:
    value = row[name]
    if name == "category":
        return f"{CATEGORY_NAMES[value]} 업종 거래"
    if pd.isna(value):
        return {
            "amount_vs_card": "최근 30일 동안 비교할 거래가 없음",
            "amount_vs_category": "최근 90일 동안 이 업종을 쓴 적이 없음",
            "minutes_since_prev": "이 카드의 첫 거래",
        }[name]
    return {
        "amount": lambda v: f"거래 금액 ${v:,.2f}",
        "hour": lambda v: f"{int(v)}시대에 일어난 거래",
        "weekday": lambda v: f"{WEEKDAYS[int(v) - 1]}요일 거래",
        "amount_vs_card": lambda v: f"이 카드의 최근 30일 평균 금액의 {v:.1f}배",
        "amount_vs_category": lambda v: f"이 업종에서 쓰던 평균 금액의 {v:.1f}배",
        "tx_count_1h": lambda v: f"직전 1시간 동안 거래 {int(v)}건",
        "tx_count_24h": lambda v: f"직전 24시간 동안 거래 {int(v)}건",
        "amount_sum_24h": lambda v: f"직전 24시간 동안 ${v:,.2f} 사용",
        "minutes_since_prev": lambda v: f"직전 거래 후 {_elapsed(v)} 다시 거래",
        "home_distance_km": lambda v: f"집에서 {v:,.0f}km 떨어진 가맹점",
    }[name](value)


def top_reasons(booster: lgb.Booster, rows: pd.DataFrame, limit: int = 3) -> list[list[dict]]:
    """거래마다 위험을 높인 피처를 기여도(로그 오즈) 순서로 돌려준다."""
    contributions = booster.predict(rows[FEATURES], pred_contrib=True)[:, :-1]
    result = []
    for values, (_, row) in zip(contributions, rows.iterrows(), strict=True):
        ranked = sorted(zip(FEATURES, values, strict=True), key=lambda item: -item[1])
        result.append(
            [
                {"feature": name, "text": describe(name, row), "contribution": round(float(v), 3)}
                for name, v in ranked[:limit]
                if v > 0
            ]
        )
    return result
