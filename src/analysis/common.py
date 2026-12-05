"""Shared paths and data loading for all analysis phases."""
from pathlib import Path

import pandas as pd

# Project root = two folders above this file (src/analysis/common.py)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_CSV = PROJECT_ROOT / "data" / "raw" / "iran_stock_market_60_symbols.csv"
REPORTS_DIR = PROJECT_ROOT / "reports"


def get_report_dir(phase: str) -> Path:
    """Return reports/<phase>/ and create it if needed."""
    folder = REPORTS_DIR / phase
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def load_raw() -> pd.DataFrame:
    """Read the original CSV (read-only) and parse dates.

    The date column mixes '2007-03-11' and '2007-03-11 00:00:00',
    so ISO8601 parsing is required.
    """
    if not RAW_CSV.exists():
        raise FileNotFoundError(f"CSV not found: {RAW_CSV}")
    df = pd.read_csv(RAW_CSV, encoding="utf-8-sig")
    df["date"] = pd.to_datetime(df["date"], format="ISO8601")
    return df.sort_values(["Symbol", "date"]).reset_index(drop=True)