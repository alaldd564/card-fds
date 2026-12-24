"""Sparkov 생성기로 합성 카드 거래를 만든다.

원본 생성기는 고객 정보에만 시드를 쓰고 거래는 매번 달라진다.
여기서는 프로필마다 모든 난수 시드를 고정해 같은 데이터를 다시 만들 수 있게 한다.
"""

import argparse
import os
import random
import subprocess
import sys
import time
from datetime import datetime
from multiprocessing import get_context
from pathlib import Path

REPO = "https://github.com/namebrandon/Sparkov_Data_Generation"
COMMIT = "b5eb45c"
ROOT = Path(__file__).resolve().parents[1]
# 원본의 버그 두 개와 비현실적인 규칙 하나를 고친다. 자세한 내용은 docs/data.md에 있다
FIXES = [
    # 날짜, 시간대, 업종을 모두 같은 난수로 뽑아 업종이 특정 달에만 나타난다
    (
        "profile_weights.py",
        "r2[:,j] = np.where(r2[:,1] <= x, x, r2[:,j])",
        "r2[:,j] = np.where(r2[:,i] <= x, x, r2[:,j])",
    ),
    # 금액은 업종 순서로 채우는데 행은 시간대 순서로 정렬해 다른 업종의 금액이 들어간다
    (
        "profile_weights.py",
        "rnds = rnds[rnds[:,5].argsort()]",
        "rnds = rnds[rnds[:,4].argsort()]",
    ),
    # 사기가 난 날의 정상 거래를 지운다. 모델이 "오늘 정상 거래가 있으면 사기가 아니다"를 배운다
    (
        "datagen_transaction.py",
        "if (is_fraud == 0 and t[1] not in fraud_dates) or is_fraud == 1:",
        "if True:",
    ),
]
GENERATOR = ROOT / "data" / "generator"
RAW = ROOT / "data" / "raw"


def fetch_generator() -> None:
    if not GENERATOR.exists():
        subprocess.run(["git", "clone", "-q", REPO, str(GENERATOR)], check=True)
    subprocess.run(["git", "-C", str(GENERATOR), "checkout", "-q", "-f", COMMIT], check=True)
    for name, before, after in FIXES:
        target = GENERATOR / name
        code = target.read_text(encoding="utf-8")
        if code.count(before) != 1:
            raise RuntimeError(f"고칠 코드를 찾지 못했습니다: {before}")
        target.write_text(code.replace(before, after), encoding="utf-8")


def _seed_everything(seed: int) -> None:
    import numpy as np
    from faker import Faker

    random.seed(seed)
    np.random.seed(seed)
    Faker.seed(seed)


def _customers(count: int, seed: int, out: Path) -> None:
    from datagen_customer import main

    _seed_everything(seed)
    main(count, seed, Path("profiles/main_config.json"), out / "customers.csv")


def _transactions(job: tuple[int, str, datetime, datetime, Path]) -> str:
    seed, profile, start, end, out = job
    from datagen_transaction import main

    _seed_everything(seed)
    main(out / "customers.csv", Path("profiles") / profile, start, end, out / f"tx_{profile}.csv")
    return profile


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--customers", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--start", default="2024-01-01")
    # 생성기는 마지막 7일에 사기를 시작하지 않는다. 일주일 더 만들고 적재할 때 잘라낸다
    parser.add_argument("--end", default="2026-01-07")
    parser.add_argument("--out", type=Path, default=RAW)
    args = parser.parse_args()
    out = args.out.resolve()

    os.environ["TZ"] = "UTC"
    # Windows에는 tzset이 없다. 시간대는 우리가 쓰지 않는 unix_time 열에만 영향을 준다
    if hasattr(time, "tzset"):
        time.tzset()
    fetch_generator()
    out.mkdir(parents=True, exist_ok=True)
    # 생성기가 상대 경로로 파일을 읽으므로 그 폴더에서 실행한다
    os.chdir(GENERATOR)
    sys.path.insert(0, str(GENERATOR))

    _customers(args.customers, args.seed, out)
    profiles = sorted(
        p.name
        for p in Path("profiles").glob("*.json")
        if not p.name.startswith("fraud_") and p.name not in {"main_config.json", "template.json"}
    )
    start, end = datetime.fromisoformat(args.start), datetime.fromisoformat(args.end)
    jobs = [(args.seed + i, name, start, end, out) for i, name in enumerate(profiles, start=1)]
    with get_context("spawn").Pool(initializer=_worker_path, initargs=(str(GENERATOR),)) as pool:
        for name in pool.imap_unordered(_transactions, jobs):
            print("완료:", name)


def _worker_path(path: str) -> None:
    os.chdir(path)
    sys.path.insert(0, path)


if __name__ == "__main__":
    main()
