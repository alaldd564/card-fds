import json

import lightgbm as lgb
import pandas as pd

from data import FEATURES, split
from score import best_threshold, report

def fit(df, features=FEATURES):
    train, stop = split(df, "train"), split(df, "stop")
    model = lgb.LGBMClassifier(
        n_estimators=2000, learning_rate=0.05, num_leaves=31, min_child_samples=200,
        subsample=0.8, subsample_freq=1, colsample_bytree=0.8, max_delta_step=1,
        random_state=42, deterministic=True, force_row_wise=True, verbose=-1,
    )
    model.fit(train[features], train["is_fraud"],
              eval_X=stop[features], eval_y=stop["is_fraud"], eval_metric="average_precision",
              callbacks=[lgb.early_stopping(50, first_metric_only=True, verbose=False)])
    return model

if __name__ == "__main__":
    df = pd.read_parquet("features.parquet")
    valid = split(df, "valid")
    model = fit(df)
    score = model.predict_proba(valid[FEATURES])[:, 1]
    threshold = best_threshold(valid["is_fraud"], score)
    print("나무", model.best_iteration_, "그루, 기준값", round(threshold, 4))
    report("LightGBM", valid["is_fraud"], score, threshold)

    model.booster_.save_model("model.txt")
    with open("model.json", "w") as file:
        json.dump({"threshold": float(threshold)}, file)
    valid.assign(score=score).to_parquet("valid_scored.parquet")
