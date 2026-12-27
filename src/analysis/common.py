from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_CSV = PROJECT_ROOT / "data" / "raw" / "iran_stock_market_60_symbols.csv"
REPORTS_DIR = PROJECT_ROOT / "reports"


def get_report_dir(phase: str) -> Path:
    folder = REPORTS_DIR / phase
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def load_raw() -> pd.DataFrame:

    if not RAW_CSV.exists():
        raise FileNotFoundError(f"CSV not found: {RAW_CSV}")
    df = pd.read_csv(RAW_CSV, encoding="utf-8-sig")
    df["date"] = pd.to_datetime(df["date"], format="ISO8601")
    return df.sort_values(["Symbol", "date"]).reset_index(drop=True)