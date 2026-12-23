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
GENERATOR = ROOT / "data" / "generator"
RAW = ROOT / "data" / "raw"


def fetch_generator() -> None:
    if not GENERATOR.exists():
        subprocess.run(["git", "clone", "-q", REPO, str(GENERATOR)], check=True)
    subprocess.run(["git", "-C", str(GENERATOR), "checkout", "-q", COMMIT], check=True)


def _seed_everything(seed: int) -> None:
    import numpy as np
    from faker import Faker

    random.seed(seed)
    np.random.seed(seed)
    Faker.seed(seed)


def _customers(count: int, seed: int) -> None:
    from datagen_customer import main

    _seed_everything(seed)
    main(count, seed, Path("profiles/main_config.json"), RAW / "customers.csv")


def _transactions(job: tuple[int, str, datetime, datetime]) -> str:
    seed, profile, start, end = job
    from datagen_transaction import main

    _seed_everything(seed)
    main(RAW / "customers.csv", Path("profiles") / profile, start, end, RAW / f"tx_{profile}.csv")
    return profile


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--customers", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--start", default="2024-01-01")
    # 생성기는 마지막 7일에 사기를 시작하지 않는다. 일주일 더 만들고 적재할 때 잘라낸다
    parser.add_argument("--end", default="2026-01-07")
    args = parser.parse_args()

    os.environ["TZ"] = "UTC"
    time.tzset()
    fetch_generator()
    RAW.mkdir(parents=True, exist_ok=True)
    # 생성기가 상대 경로로 파일을 읽으므로 그 폴더에서 실행한다
    os.chdir(GENERATOR)
    sys.path.insert(0, str(GENERATOR))

    _customers(args.customers, args.seed)
    profiles = sorted(
        p.name
        for p in Path("profiles").glob("*.json")
        if not p.name.startswith("fraud_") and p.name not in {"main_config.json", "template.json"}
    )
    start, end = datetime.fromisoformat(args.start), datetime.fromisoformat(args.end)
    jobs = [(args.seed + i, name, start, end) for i, name in enumerate(profiles, start=1)]
    with get_context("spawn").Pool(initializer=_worker_path, initargs=(str(GENERATOR),)) as pool:
        for name in pool.imap_unordered(_transactions, jobs):
            print("완료:", name)


def _worker_path(path: str) -> None:
    os.chdir(path)
    sys.path.insert(0, path)


if __name__ == "__main__":
    main()
