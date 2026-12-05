"""Phase 2 - Missing data investigation.

Run from the project root:
    python src/analysis/phase2_missing.py
"""
import pandas as pd

from common import get_report_dir, load_raw

OUT = get_report_dir("phase2")
pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 50)
pd.set_option("display.max_rows", 200)

PRICE_COLS = ["open", "high", "low", "close", "adjClose", "yesterday",
              "value", "volume", "count"]
INVESTOR_COLS = [
    "individual_buy_count", "corporate_buy_count",
    "individual_sell_count", "corporate_sell_count",
    "individual_buy_vol", "corporate_buy_vol",
    "individual_sell_vol", "corporate_sell_vol",
    "individual_buy_value", "corporate_buy_value",
    "individual_sell_value", "corporate_sell_value",
    "individual_ownership_change",
]
# mean-price column -> the volume column it is computed from
MEAN_PRICE_SOURCE = {
    "individual_buy_mean_price": "individual_buy_vol",
    "individual_sell_mean_price": "individual_sell_vol",
    "corporate_buy_mean_price": "corporate_buy_vol",
    "corporate_sell_mean_price": "corporate_sell_vol",
}


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def check_no_price_rows(df: pd.DataFrame) -> None:
    """A. The 241 rows with no price: where are they and what else is empty?"""
    section("A. ROWS WITHOUT PRICE (close is missing)")
    bad = df[df["close"].isna()]
    print("Rows:", len(bad))
    print("Rows where ALL price/trade columns are missing:",
          int(bad[PRICE_COLS].isna().all(axis=1).sum()))
    print("Rows that still have investor data:",
          int(bad[INVESTOR_COLS].notna().any(axis=1).sum()))

    by_symbol = bad.groupby("Symbol").size().sort_values(ascending=False)
    by_year = bad.groupby(bad["date"].dt.year).size()
    print("\nBy symbol (top 15):")
    print(by_symbol.head(15).to_string())
    print("\nBy year:")
    print(by_year.to_string())
    print("\nFirst 10 rows:")
    print(bad[["Symbol", "date"]].head(10).to_string(index=False))
    by_symbol.to_csv(OUT / "no_price_by_symbol.csv", encoding="utf-8-sig")


def check_investor_missing(df: pd.DataFrame) -> None:
    """B. Is missing investor data a block at the start, or holes inside?"""
    section("B. INVESTOR DATA COVERAGE PER SYMBOL")
    has_inv = df[INVESTOR_COLS].notna().any(axis=1)
    rows = []
    for sym, g in df.groupby("Symbol"):
        flag = has_inv.loc[g.index]
        first_inv = g.loc[flag, "date"].min()
        if pd.isna(first_inv):
            leading, holes = len(g), 0
        else:
            leading = int((g["date"] < first_inv).sum())
            after = g["date"] >= first_inv
            holes = int((~flag[after]).sum())
        rows.append({
            "Symbol": sym,
            "first_date": g["date"].min(),
            "first_investor_date": first_inv,
            "leading_missing_rows": leading,
            "holes_after_start": holes,
        })
    cov = pd.DataFrame(rows).sort_values("first_investor_date")
    print(cov.to_string(index=False))
    print("\nTotal leading missing rows:", int(cov["leading_missing_rows"].sum()))
    print("Total holes after investor data starts:", int(cov["holes_after_start"].sum()))
    cov.to_csv(OUT / "investor_coverage.csv", index=False, encoding="utf-8-sig")


def check_mean_price(df: pd.DataFrame) -> None:
    """C. Are missing mean prices explained by zero volume?"""
    section("C. MEAN-PRICE COLUMNS vs ZERO VOLUME")
    rows = []
    for mean_col, vol_col in MEAN_PRICE_SOURCE.items():
        rows.append({
            "column": mean_col,
            "missing_while_volume_positive": int((df[mean_col].isna() & (df[vol_col] > 0)).sum()),
            "present_while_volume_zero": int((df[mean_col].notna() & (df[vol_col] == 0)).sum()),
        })
    print(pd.DataFrame(rows).to_string(index=False))


def check_market_calendar(df: pd.DataFrame) -> None:
    """D. Dates on which NO symbol has data = market-wide gaps."""
    section("D. MARKET-WIDE GAPS (longer than 14 days)")
    days = pd.Series(df["date"].drop_duplicates().sort_values().values)
    gap = days.diff().dt.days
    big = gap > 14
    gaps = pd.DataFrame({
        "last_day_before_gap": days.shift(1)[big],
        "first_day_after_gap": days[big],
        "gap_days": gap[big],
    })
    print(gaps.to_string(index=False))
    print("\nDistinct trading dates per year:")
    print(days.groupby(days.dt.year).size().to_string())
    gaps.to_csv(OUT / "market_gaps.csv", index=False, encoding="utf-8-sig")


def main() -> None:
    df = load_raw()
    check_no_price_rows(df)
    check_investor_missing(df)
    check_mean_price(df)
    check_market_calendar(df)
    print(f"\nSaved tables to: {OUT}")


if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError as err:
        print(f"ERROR: {err}")