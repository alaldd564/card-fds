"""LightGBM 학습."""

import lightgbm as lgb
import pandas as pd

from fds.features import FEATURES

# 학습 구간의 마지막 두 달로 트리 개수를 정한다. 검증 구간은 비교와 기준값 결정에만 쓴다
EARLY_STOP_FROM = "2025-05-01"

PARAMS = {
    "learning_rate": 0.05,
    "num_leaves": 31,
    "min_child_samples": 200,
    "subsample": 0.8,
    "subsample_freq": 1,
    "colsample_bytree": 0.8,
    # 사기가 드물면 한 번에 큰 값을 더하다 학습이 불안정해질 수 있어 폭을 제한한다
    "max_delta_step": 1,
    "random_state": 42,
    "n_jobs": 4,
    "deterministic": True,
    "force_row_wise": True,
    "verbose": -1,
}


def train(
    df: pd.DataFrame,
    features: list[str] = FEATURES,
    stop_from: str = EARLY_STOP_FROM,
    **overrides,
) -> lgb.LGBMClassifier:
    """클래스 가중치를 쓰지 않아 예측값을 확률로 읽을 수 있다."""
    recent = df["ts"] >= stop_from
    fit, stop = df[~recent], df[recent]
    model = lgb.LGBMClassifier(**{"n_estimators": 2000, **PARAMS, **overrides})
    return model.fit(
        fit[features],
        fit["is_fraud"],
        eval_X=stop[features],
        eval_y=stop["is_fraud"],
        eval_metric="average_precision",
        callbacks=[lgb.early_stopping(50, first_metric_only=True, verbose=False)],
    )
