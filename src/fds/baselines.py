"""모델이 넘어야 할 기준선: 단순 규칙과 로지스틱 회귀."""

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

SKEWED = [
    "amount",
    "amount_vs_card",
    "amount_vs_category",
    "tx_count_1h",
    "tx_count_24h",
    "amount_sum_24h",
    "minutes_since_prev",
    "home_distance_km",
]


def rule_score(df: pd.DataFrame) -> np.ndarray:
    """사람이 바로 이해하는 조건 세 개 중 몇 개에 해당하는지 센다(0~3점)."""
    night = df["hour"].ge(22) | df["hour"].lt(4)
    large = df["amount"].ge(200)
    unusual = df["amount_vs_card"].ge(3)
    return (night.astype(int) + large.astype(int) + unusual.astype(int)).to_numpy()


def make_logistic():
    numeric = make_pipeline(
        SimpleImputer(strategy="median"), FunctionTransformer(np.log1p), StandardScaler()
    )
    onehot = OneHotEncoder(handle_unknown="ignore")
    return make_pipeline(
        ColumnTransformer([("num", numeric, SKEWED), ("cat", onehot, ["category", "hour"])]),
        LogisticRegression(max_iter=500),
    )
