import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from data import split
from score import best_threshold, report

df = pd.read_parquet("features.parquet")
train = pd.concat([split(df, "train"), split(df, "stop")])
valid = split(df, "valid")

report("경보 없음", valid["is_fraud"], np.zeros(len(valid)), 1)

night = (valid["hour"] >= 22) | (valid["hour"] < 4)
large = valid["amount"] >= 200
unusual = valid["amount_vs_card"] >= 3
report("단순 규칙", valid["is_fraud"], night.astype(int) + large.astype(int) + unusual.astype(int), 2)

numbers = ["amount", "amount_vs_card", "amount_vs_category", "tx_count_1h",
           "tx_count_24h", "amount_sum_24h", "minutes_since_prev"]
prepare = ColumnTransformer([
    ("number", make_pipeline(SimpleImputer(strategy="median"),
                             FunctionTransformer(np.log1p), StandardScaler()), numbers),
    ("name", OneHotEncoder(handle_unknown="ignore"), ["category", "hour"]),
])
model = make_pipeline(prepare, LogisticRegression(max_iter=500))
model.fit(train, train["is_fraud"])
score = model.predict_proba(valid)[:, 1]
report("로지스틱 회귀", valid["is_fraud"], score, best_threshold(valid["is_fraud"], score))
