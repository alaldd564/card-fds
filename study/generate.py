import os
import random
import subprocess
import sys
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path

HOME = Path(__file__).resolve().parent
GENERATOR = HOME / "generator"
RAW = HOME / "raw"
START, END = datetime(2024, 1, 1), datetime(2026, 1, 7)
CUSTOMERS = 1000
SEED = 42

FIXES = [
    ("profile_weights.py",
     "r2[:,j] = np.where(r2[:,1] <= x, x, r2[:,j])",
     "r2[:,j] = np.where(r2[:,i] <= x, x, r2[:,j])"),
    ("profile_weights.py",
     "rnds = rnds[rnds[:,5].argsort()]",
     "rnds = rnds[rnds[:,4].argsort()]"),
    ("datagen_transaction.py",
     "if (is_fraud == 0 and t[1] not in fraud_dates) or is_fraud == 1:",
     "if True:"),
]

def download():
    if not GENERATOR.exists():
        url = "https://github.com/namebrandon/Sparkov_Data_Generation"
        subprocess.run(["git", "clone", url, str(GENERATOR)], check=True)
    subprocess.run(["git", "-C", str(GENERATOR), "checkout", "-f", "b5eb45c"], check=True)
    for name, before, after in FIXES:
        path = GENERATOR / name
        code = path.read_text(encoding="utf-8")
        assert code.count(before) == 1, "고칠 줄을 찾지 못했어요"
        path.write_text(code.replace(before, after), encoding="utf-8")

def fix_seed(seed):
    import numpy as np
    from faker import Faker
    random.seed(seed)
    np.random.seed(seed)
    Faker.seed(seed)

def enter():
    os.chdir(GENERATOR)
    sys.path.insert(0, str(GENERATOR))

def make_transactions(job):
    seed, profile = job
    enter()
    from datagen_transaction import main
    fix_seed(seed)
    main(RAW / "customers.csv", Path("profiles") / profile, START, END, RAW / f"tx_{profile}.csv")
    return profile

if __name__ == "__main__":
    download()
    RAW.mkdir(exist_ok=True)
    enter()
    from datagen_customer import main as make_customers
    fix_seed(SEED)
    make_customers(CUSTOMERS, SEED, Path("profiles/main_config.json"), RAW / "customers.csv")

    skip = {"main_config.json", "template.json"}
    names = sorted(p.name for p in Path("profiles").glob("*.json"))
    names = [n for n in names if n not in skip and not n.startswith("fraud_")]
    jobs = [(SEED + i, name) for i, name in enumerate(names, start=1)]
    with Pool() as pool:
        for name in pool.imap_unordered(make_transactions, jobs):
            print("완료", name)
