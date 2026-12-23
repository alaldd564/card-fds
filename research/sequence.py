"""사람이 만든 피처 없이 거래 순서만 보는 GRU로 같은 비교를 한다.

실행: python research/sequence.py SEED... (matrix.py를 먼저 실행해 둔다)
PyTorch는 이 스크립트만 쓰므로 프로젝트 의존성에 넣지 않았다.
"""

import json
import sys

import numpy as np
import pandas as pd
import torch
from matrix import evaluate, frauds_after_legit
from sklearn.metrics import average_precision_score
from torch import nn
from worlds import STUDY, WORLDS, build

from fds.features import CATEGORIES, SPLITS
from fds.metrics import best_threshold
from fds.model import EARLY_STOP_FROM

LENGTH = 10  # 현재 거래 앞의 거래 수
NEGATIVE_RATE = 0.05
EPOCHS = 6


def tensors(df: pd.DataFrame) -> dict[str, np.ndarray]:
    """카드별로 이어 붙인 거래와, 각 거래의 카드 안 순서."""
    df = df.sort_values(["card_id", "ts", "tx_id"], ignore_index=True)
    gap = df.groupby("card_id")["ts"].diff().dt.total_seconds().fillna(30 * 86400)
    seconds = (df["ts"] - df["ts"].dt.normalize()).dt.total_seconds() / 86400 * 2 * np.pi
    numeric = np.column_stack(
        [np.log1p(df["amount"]) / 3 - 1, np.sin(seconds), np.cos(seconds), np.log1p(gap) / 5 - 2]
    )
    return {
        "df": df,
        "x": numeric.astype("float32"),
        "category": pd.Categorical(df["category"], categories=CATEGORIES).codes.astype("int64") + 1,
        "position": df.groupby("card_id").cumcount().to_numpy(),
    }


class Net(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        self.category = nn.Embedding(len(CATEGORIES) + 1, 8, padding_idx=0)
        self.gru = nn.GRU(12, 64, batch_first=True)
        self.head = nn.Sequential(nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 1))

    def forward(self, x, category):
        out, _ = self.gru(torch.cat([x, self.category(category)], dim=2))
        return self.head(out[:, -1]).squeeze(1)


def batch(data: dict, rows: np.ndarray):
    offsets = np.arange(-LENGTH, 1)
    index = rows[:, None] + offsets
    outside = -offsets[None, :] > data["position"][rows][:, None]
    index = np.where(outside, 0, index)
    x, category = data["x"][index], data["category"][index]
    x[outside], category[outside] = 0, 0
    return torch.from_numpy(x), torch.from_numpy(category)


def predict(net: Net, data: dict, rows: np.ndarray) -> np.ndarray:
    net.eval()
    with torch.inference_mode():
        parts = [
            torch.sigmoid(net(*batch(data, part)))
            for part in np.array_split(rows, 1 + len(rows) // 8192)
        ]
    return torch.cat(parts).numpy()


def rows_between(data: dict, start, end) -> np.ndarray:
    ts = data["df"]["ts"]
    return np.flatnonzero((ts >= start) & (ts < end))


def fit(data: dict, seed: int) -> Net:
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    y = data["df"]["is_fraud"].to_numpy().astype("float32")
    start, end = SPLITS["train"]
    rows, stop = (
        rows_between(data, start, EARLY_STOP_FROM),
        rows_between(data, EARLY_STOP_FROM, end),
    )
    positives, negatives = rows[y[rows] == 1], rows[y[rows] == 0]
    net = Net()
    optimizer = torch.optim.Adam(net.parameters(), lr=3e-3)
    best, state = -1.0, None
    for _ in range(EPOCHS):
        net.train()
        # 정상 거래는 5%만 뽑고 20배 가중해 원래 비율의 손실을 유지한다. 매번 다시 뽑는다
        chosen = rng.permutation(
            np.concatenate([positives, negatives[rng.random(len(negatives)) < NEGATIVE_RATE]])
        )
        for part in np.array_split(chosen, len(chosen) // 512):
            target = torch.from_numpy(y[part])
            weight = torch.where(target == 1, 1.0, 1 / NEGATIVE_RATE)
            loss = nn.functional.binary_cross_entropy_with_logits(
                net(*batch(data, part)), target, weight
            )
            optimizer.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            optimizer.step()
        score = average_precision_score(y[stop], predict(net, data, stop))
        if score > best:
            best, state = score, {k: v.clone() for k, v in net.state_dict().items()}
    net.load_state_dict(state)
    return net


def run(seed: int) -> list[dict]:
    worlds = build(seed)
    mixed = frauds_after_legit(worlds["kept"])
    data = {name: tensors(df) for name, df in worlds.items()}
    rows = []
    for source in WORLDS:
        net = fit(data[source], seed)
        valid = rows_between(data[source], *SPLITS["valid"])
        y = data[source]["df"]["is_fraud"].to_numpy()
        threshold = best_threshold(y[valid], predict(net, data[source], valid))
        for target in WORLDS:
            test = rows_between(data[target], *SPLITS["test"])
            result = evaluate(
                data[target]["df"].iloc[test], predict(net, data[target], test), threshold, mixed
            )
            rows.append(
                {
                    "seed": seed,
                    "features": "sequence",
                    "model": "gru",
                    "train": source,
                    "test": target,
                    **{k: float(v) for k, v in result.items()},
                }
            )
        print(seed, source, {r["test"]: round(r["pr_auc"], 3) for r in rows[-3:]}, flush=True)
    return rows


if __name__ == "__main__":
    for value in sys.argv[1:]:
        result = run(int(value))
        (STUDY / f"sequence_{value}.json").write_text(json.dumps(result, indent=1) + "\n")
