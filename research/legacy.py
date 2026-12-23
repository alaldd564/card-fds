"""Kaggle 배포자가 2020년에 올린 생성기 코드(커밋 79cfe2c)로 데이터를 만든다.

Kaggle의 fraudTrain.csv와 같은 파일이 아니다. 같은 코드 계열에서도 규칙이 있는지 보기 위한 재현이다.
정상 거래를 지우는 조건만 빼고 만든 다음 worlds.py에서 똑같은 조건으로 지운다.
"""

import argparse
import contextlib
import os
import random
import runpy
import subprocess
import sys
from datetime import date
from multiprocessing import get_context
from pathlib import Path

REPO = "https://github.com/namebrandon/Sparkov_Data_Generation"
COMMIT = "79cfe2cdceb7970147759da01fb4adafd46c8a3e"
RULE = "if is_fraud == 0 and groups[1] not in fraud_dates:"
START, END = date(2024, 1, 1), date(2026, 1, 7)


def fetch(target: Path) -> None:
    if not target.exists():
        subprocess.run(["git", "clone", "-q", REPO, str(target)], check=True)
    subprocess.run(["git", "-C", str(target), "checkout", "-q", "-f", COMMIT], check=True)
    script = target / "datagen_transaction.py"
    code = script.read_text()
    if code.count(RULE) != 1:
        raise RuntimeError("정상 거래를 지우는 조건을 찾지 못했습니다")
    script.write_text(code.replace(RULE, "if is_fraud == 0:"))


def _run(job: tuple[Path, int, list[str], Path]) -> str:
    home, seed, argv, out = job
    import numpy as np
    from faker import Faker

    os.chdir(home)
    sys.path.insert(0, str(home))
    random.seed(seed)
    np.random.seed(seed)
    Faker.seed(seed)
    # NumPy 2에서 사라진 함수. 끝값을 포함한다
    np.random.random_integers = lambda low, high: np.random.randint(low, high + 1)
    sys.argv = argv
    with out.open("w") as file, contextlib.redirect_stdout(file):
        runpy.run_path(argv[0], run_name="__main__")
    return out.name


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--home", type=Path, default=Path("data/generator_2020"))
    parser.add_argument("--customers", default="1000")
    parser.add_argument("--workers", type=int, default=os.cpu_count())
    args = parser.parse_args()
    home, out = args.home.resolve(), args.out.resolve()
    fetch(home)
    out.mkdir(parents=True, exist_ok=True)
    customers = out / "customers.csv"
    dates = [day.strftime("%m-%d-%Y") for day in (START, END)]
    profiles = sorted(
        path.name
        for path in (home / "profiles").glob("*.json")
        if not path.name.startswith("fraud_")
        and path.name not in ("main_config.json", "template.json")
    )
    create = ["datagen_customer.py", args.customers, str(args.seed), "profiles/main_config.json"]
    jobs = [
        (
            home,
            args.seed + i,
            ["datagen_transaction.py", str(customers), f"profiles/{name}", *dates],
            out / f"tx_{name}.csv",
        )
        for i, name in enumerate(profiles, start=1)
    ]
    with get_context("spawn").Pool(args.workers, maxtasksperchild=1) as pool:
        pool.apply(_run, [(home, args.seed, create, customers)])
        for name in pool.imap_unordered(_run, jobs):
            print("완료:", name, flush=True)


if __name__ == "__main__":
    main()
