"""Phase 1 - Dataset structure overview.

Run from the project root:
    python src/analysis/phase1_overview.py
Outputs are printed and saved in reports/phase1/.
"""
import matplotlib

matplotlib.use("Agg")  # save figures to files, no pop-up windows
import matplotlib.pyplot as plt
import pandas as pd

from common import RAW_CSV, get_report_dir, load_raw

OUT = get_report_dir("phase1")
pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 50)


def column_overview(df: pd.DataFrame) -> pd.DataFrame:
    """One row per column: type, missing values, zeros, min/max."""
    rows = []
    for col in df.columns:
        s = df[col]
        comparable = pd.api.types.is_numeric_dtype(s) or pd.api.types.is_datetime64_any_dtype(s)
        rows.append({
            "column": col,
            "dtype": str(s.dtype),
            "non_null": int(s.notna().sum()),
            "missing": int(s.isna().sum()),
            "missing_pct": round(s.isna().mean() * 100, 2),
            "unique": int(s.nunique()),
            "zeros": int((s == 0).sum()) if pd.api.types.is_numeric_dtype(s) else None,
            "min": s.min() if comparable else None,
            "max": s.max() if comparable else None,
        })
    return pd.DataFrame(rows)


def symbol_coverage(df: pd.DataFrame) -> pd.DataFrame:
    """Per symbol: row count, first/last date, gaps between records.

    Iranian markets trade roughly 220-240 days a year, so a much lower
    rows_per_year suggests missing days (or long trading halts).
    """
    cov = df.groupby("Symbol")["date"].agg(rows="count", first_date="min", last_date="max")
    cov["span_years"] = ((cov["last_date"] - cov["first_date"]).dt.days / 365.25).round(1)
    cov["rows_per_year"] = (cov["rows"] / cov["span_years"]).round(0)

    gaps = df.groupby("Symbol")["date"].diff().dt.days
    cov["max_gap_days"] = gaps.groupby(df["Symbol"]).max()
    cov["gaps_over_30d"] = (gaps > 30).groupby(df["Symbol"]).sum()
    return cov.sort_values("first_date")


def rows_per_year(df: pd.DataFrame) -> pd.DataFrame:
    """Rows and number of active symbols in each year."""
    by_year = df.groupby(df["date"].dt.year).agg(
        rows=("Symbol", "size"), symbols=("Symbol", "nunique")
    )
    by_year.index.name = "year"
    return by_year


def main() -> None:
    df = load_raw()

    cols = column_overview(df)
    cov = symbol_coverage(df)
    years = rows_per_year(df)

    # Short text summary
    summary = [
        f"File: {RAW_CSV}",
        f"Shape: {df.shape[0]} rows x {df.shape[1]} columns",
        f"Memory: {df.memory_usage(deep=True).sum() / 1e6:.1f} MB",
        f"Date range: {df['date'].min().date()} to {df['date'].max().date()}",
        f"Symbols: {df['Symbol'].nunique()}",
        f"Duplicate (Symbol, date) rows: {int(df.duplicated(['Symbol', 'date']).sum())}",
        f"Rows with no close price: {int(df['close'].isna().sum())}",
    ]
    text = "\n".join(summary)
    print(text)
    (OUT / "overview.txt").write_text(text, encoding="utf-8")

    print("\n=== COLUMNS ===")
    print(cols.to_string(index=False))
    print("\n=== SYMBOL COVERAGE (sorted by first date) ===")
    print(cov.to_string())
    print("\n=== ROWS AND SYMBOLS PER YEAR ===")
    print(years.to_string())

    # utf-8-sig so Excel shows the Persian symbols correctly
    cols.to_csv(OUT / "columns_overview.csv", index=False, encoding="utf-8-sig")
    cov.to_csv(OUT / "symbol_coverage.csv", encoding="utf-8-sig")
    years.to_csv(OUT / "rows_per_year.csv", encoding="utf-8-sig")

    # Figure: how many symbols have data each year
    fig, ax = plt.subplots(figsize=(10, 4))
    years["symbols"].plot(kind="bar", ax=ax)
    ax.set_title("Number of symbols with data, per year")
    ax.set_xlabel("Year")
    ax.set_ylabel("Symbols")
    fig.tight_layout()
    fig.savefig(OUT / "symbols_per_year.png", dpi=150)
    plt.close(fig)

    print(f"\nSaved all outputs to: {OUT}")


if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError as err:
        print(f"ERROR: {err}")
        print("Check that the CSV is inside data/raw/ with the exact file name.")