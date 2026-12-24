from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "fds.duckdb"
REPORTS = ROOT / "reports"
ARTIFACTS = ROOT / "artifacts"
