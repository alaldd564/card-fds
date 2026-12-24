"""공개 데이터를 읽어 research/audit.py로 감사하고 reports/audit/에 결과를 적는다.

실행: PYTHONPATH=research python research/benchmarks.py 이름 경로 [이름 경로 ...]
이름은 LOADERS의 키다. 경로는 각 데이터를 받아 푼 폴더다. 데이터 파일은 저장소에 넣지 않는다.
"""

import json
import sys
from pathlib import Path

import duckdb
import pandas as pd
from audit import audit

from fds.paths import REPORTS

# 시각 없이 날짜만 있는 데이터
DAILY = {"banksim"}


def read(path: Path, entity: str, ts: str, label: str) -> pd.DataFrame:
    source = f"read_parquet('{path}')" if path.suffix == ".parquet" else f"read_csv('{path}')"
    query = f"SELECT {entity} AS entity, {ts} AS ts, CAST({label} AS TINYINT) AS label"
    return duckdb.sql(f"{query} FROM {source}").df()


def generated(folder: Path, world: str) -> pd.DataFrame:
    """생성기 시드 열 개를 이어 붙인다. 시드가 다르면 다른 카드다."""
    parts = []
    for seed in range(201, 211):
        path = folder / f"features_{seed}_{world}.parquet"
        parts.append(read(path, f"card_id || '-{seed}'", "ts", "is_fraud"))
    return pd.concat(parts, ignore_index=True)


def sparkov_kaggle(folder: Path) -> pd.DataFrame:
    clock = "make_timestamp(unix_time * 1000000)"
    names = ("fraudTrain.csv", "fraudTest.csv")
    return pd.concat([read(folder / n, "cc_num", clock, "is_fraud") for n in names])


def handbook(folder: Path) -> pd.DataFrame:
    # 원래 배포 형식이 pickle이다. 공식 저장소에서 받은 파일만 넣는다
    df = pd.concat([pd.read_pickle(path) for path in sorted((folder / "data").glob("*.pkl"))])
    names = {"CUSTOMER_ID": "entity", "TX_DATETIME": "ts", "TX_FRAUD": "label"}
    return df[list(names)].rename(columns=names)


def paysim(folder: Path) -> pd.DataFrame:
    path = next(folder.glob("*.csv"))
    clock = "TIMESTAMP '2020-01-01' + to_hours(CAST(step - 1 AS INTEGER))"
    return read(path, "nameOrig", clock, "isFraud")


def banksim(folder: Path) -> pd.DataFrame:
    clock = "TIMESTAMP '2020-01-01' + to_days(CAST(step AS INTEGER))"
    return read(next(folder.glob("bs1*.csv")), "customer", clock, "fraud")


def ibm_ccf(folder: Path) -> pd.DataFrame:
    clock = """make_timestamp(Year, Month, Day, CAST(split_part(CAST("Time" AS VARCHAR), ':', 1)
        AS BIGINT), CAST(split_part(CAST("Time" AS VARCHAR), ':', 2) AS BIGINT), 0)"""
    path = next(folder.glob("credit_card_transactions*.csv"))
    return read(path, '"User" * 100 + Card', clock, "\"Is Fraud?\" = 'Yes'")


def ibm_aml(folder: Path) -> pd.DataFrame:
    # Account 열이 둘이라 두 번째 것의 이름이 바뀐다. 보내는 계좌는 첫 번째다
    entity = 'CAST("From Bank" AS VARCHAR) || \'-\' || CAST("Account" AS VARCHAR)'
    return read(folder / "HI-Small_Trans.csv", entity, '"Timestamp"', '"Is Laundering"')


def ibm_aml_head(folder: Path) -> pd.DataFrame:
    # 9월 11일부터는 하루 수백 건도 안 되고 대부분 세탁 거래다
    df = ibm_aml(folder)
    return df[df["ts"] < "2022-09-11"]


def saml_d(folder: Path) -> pd.DataFrame:
    clock = 'CAST("Date" AS DATE) + CAST("Time" AS TIME)'
    return read(folder / "SAML-D.csv", "Sender_account", clock, "Is_laundering")


def amaretto(folder: Path) -> pd.DataFrame:
    entity = "CAST(replace(Originator, 'Client_', '') AS INTEGER)"
    return read(folder / "amaretto_dataset_anon.csv", entity, "EntryDate", "Anomaly > 0")


LOADERS = {
    "sparkov-removed": lambda folder: generated(folder, "removed"),
    "sparkov-kept": lambda folder: generated(folder, "kept"),
    "sparkov-repaired": lambda folder: generated(folder, "repaired"),
    "sparkov-kaggle": sparkov_kaggle,
    "handbook": handbook,
    "paysim": paysim,
    "banksim": banksim,
    "ibm-ccf": ibm_ccf,
    "ibm-aml-hi-small": ibm_aml,
    "ibm-aml-hi-small-head": ibm_aml_head,
    "saml-d": saml_d,
    "amaretto": amaretto,
}


def main(arguments: list[str]) -> None:
    folder = REPORTS / "audit"
    folder.mkdir(exist_ok=True)
    for name, path in zip(arguments[::2], arguments[1::2], strict=True):
        result = audit(LOADERS[name](Path(path)), daily=name in DAILY)
        text = json.dumps({"dataset": name, **result}, ensure_ascii=False, indent=1)
        (folder / f"{name}.json").write_text(text + "\n", encoding="utf-8")
        shown = {k: result[k] for k in ("compared_days", "negatives", "before", "all", "verdict")}
        print(name, json.dumps(shown, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
