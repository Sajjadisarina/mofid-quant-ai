"""Phase 3 - Data integrity checks.

Run from the project root:
    python src/analysis/phase3_integrity.py
"""
import pandas as pd

from common import get_report_dir, load_raw

OUT = get_report_dir("phase3")
pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 50)
pd.set_option("display.max_rows", 200)

INVESTOR_COLS = [
    "individual_buy_count", "corporate_buy_count",
    "individual_sell_count", "corporate_sell_count",
    "individual_buy_vol", "corporate_buy_vol",
    "individual_sell_vol", "corporate_sell_vol",
    "individual_buy_value", "corporate_buy_value",
    "individual_sell_value", "corporate_sell_value",
    "individual_ownership_change",
]
TOLERANCE = 0.001  # 0.1% relative difference is accepted as rounding


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def check_weekdays(df: pd.DataFrame) -> None:
    """A. Which weekdays have trading dates? (Iran usually trades Sat-Wed)"""
    section("A. TRADING DATES BY WEEKDAY (distinct dates per year)")
    days = df["date"].drop_duplicates()
    names = {0: "Mon", 1: "Tue", 2: "Wed", 3: "Thu", 4: "Fri", 5: "Sat", 6: "Sun"}
    order = ["Sat", "Sun", "Mon", "Tue", "Wed", "Thu", "Fri"]
    table = pd.crosstab(days.dt.year, days.dt.day_of_week.map(names))
    table = table.reindex(columns=order, fill_value=0)
    print(table.to_string())
    table.to_csv(OUT / "weekday_by_year.csv", encoding="utf-8-sig")


def check_no_price_rows(df: pd.DataFrame) -> None:
    """B. What do the investor columns contain in the 241 rows with no price?"""
    section("B. INVESTOR COLUMNS INSIDE THE ROWS WITHOUT PRICE")
    bad = df[df["close"].isna()]
    all_zero = (bad[INVESTOR_COLS].fillna(0) == 0).all(axis=1)
    print("Rows without price:", len(bad))
    print("Rows where every investor column is 0 or empty:", int(all_zero.sum()))
    print("Rows with at least one non-zero investor value:", int((~all_zero).sum()))
    print()
    print(bad[INVESTOR_COLS].describe().T[["count", "min", "max"]].to_string())


def check_investor_totals(df: pd.DataFrame) -> None:
    """C. Buy and sell totals (individual + corporate) vs volume and value."""
    section("C. INVESTOR TOTALS vs VOLUME AND VALUE")
    d = df[
        df["individual_buy_vol"].notna() & (df["volume"] > 0) & (df["value"] > 0)
    ].copy()

    d["buy_vol_diff"] = ((d["individual_buy_vol"] + d["corporate_buy_vol"]) - d["volume"]).abs() / d["volume"]
    d["sell_vol_diff"] = ((d["individual_sell_vol"] + d["corporate_sell_vol"]) - d["volume"]).abs() / d["volume"]
    d["buy_val_diff"] = ((d["individual_buy_value"] + d["corporate_buy_value"]) - d["value"]).abs() / d["value"]
    d["sell_val_diff"] = ((d["individual_sell_value"] + d["corporate_sell_value"]) - d["value"]).abs() / d["value"]

    rows = []
    for col in ["buy_vol_diff", "sell_vol_diff", "buy_val_diff", "sell_val_diff"]:
        bad = d[col] > TOLERANCE
        rows.append({
            "check": col,
            "rows_checked": len(d),
            "mismatches": int(bad.sum()),
            "mismatch_pct": round(bad.mean() * 100, 2),
            "median_diff": d[col].median(),
            "max_diff": d[col].max(),
        })
    summary = pd.DataFrame(rows)
    print(summary.to_string(index=False))
    summary.to_csv(OUT / "investor_totals_summary.csv", index=False, encoding="utf-8-sig")

    print("\nShare of rows with buy-volume mismatch, by year:")
    by_year = (d["buy_vol_diff"] > TOLERANCE).groupby(d["date"].dt.year).mean().round(3)
    print(by_year.to_string())

    print("\n10 worst buy-volume mismatches:")
    cols = ["Symbol", "date", "volume", "individual_buy_vol", "corporate_buy_vol", "buy_vol_diff"]
    print(d.sort_values("buy_vol_diff", ascending=False)[cols].head(10).to_string(index=False))


def main() -> None:
    df = load_raw()
    check_weekdays(df)
    check_no_price_rows(df)
    check_investor_totals(df)
    print(f"\nSaved tables to: {OUT}")


if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError as err:
        print(f"ERROR: {err}")