"""Phase 4 - Financial validation.

Run from the project root:
    python src/analysis/phase4_financial.py
"""
import numpy as np
import pandas as pd

from common import get_report_dir, load_raw

OUT = get_report_dir("phase4")
pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 50)
pd.set_option("display.max_rows", 200)

PRICE_COLS = ["open", "high", "low", "close", "adjClose", "yesterday"]
SHOW = ["Symbol", "date", "open", "high", "low", "close", "adjClose", "yesterday"]


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def check_ohlc(df: pd.DataFrame) -> None:
    """A. Do open/high/low/close/adjClose respect the day's high-low range?"""
    section("A. OPEN / HIGH / LOW / CLOSE RELATIONSHIPS")
    d = df[df["close"].notna()].copy()
    d["high_lt_low"] = d["high"] < d["low"]
    d["open_out"] = (d["open"] > d["high"]) | (d["open"] < d["low"])
    d["close_out"] = (d["close"] > d["high"]) | (d["close"] < d["low"])
    d["adj_out"] = (d["adjClose"] > d["high"]) | (d["adjClose"] < d["low"])
    flags = ["high_lt_low", "open_out", "close_out", "adj_out"]

    print("Rows checked:", len(d))
    print(d[flags].sum().to_string())
    print("\nViolations by year:")
    print(d.groupby(d["date"].dt.year)[flags].sum().to_string())

    for flag in flags:
        sub = d[d[flag]]
        if len(sub):
            print(f"\nExamples for {flag} (up to 10 of {len(sub)}):")
            print(sub[SHOW].head(10).to_string(index=False))

    bad = d[d[flags].any(axis=1)]
    bad[SHOW + flags].to_csv(OUT / "ohlc_violations.csv", index=False, encoding="utf-8-sig")


def check_zeros(df: pd.DataFrame) -> None:
    """B. Zero values in price and trade columns."""
    section("B. ZERO VALUES")
    cols = PRICE_COLS + ["value", "volume", "count"]
    d = df[df["close"].notna()]
    print("Zeros per column (rows with a close price):")
    print((d[cols] == 0).sum().to_string())
    any_zero = (d[cols] == 0).any(axis=1)
    sub = d.loc[any_zero, ["Symbol", "date"] + cols]
    print(f"\nRows with at least one zero: {len(sub)} (showing up to 30)")
    print(sub.head(30).to_string(index=False))
    sub.to_csv(OUT / "zero_rows.csv", index=False, encoding="utf-8-sig")


def check_value_volume(df: pd.DataFrame) -> None:
    """C. value / volume is the average trade price; it must lie inside [low, high]."""
    section("C. VALUE / VOLUME vs DAILY PRICE RANGE")
    d = df[
        (df["volume"] > 0) & (df["value"] > 0) & (df["low"] > 0) & df["high"].notna()
    ].copy()
    d["implied_price"] = d["value"] / d["volume"]
    above = d["implied_price"] / d["high"] - 1
    below = 1 - d["implied_price"] / d["low"]
    d["outside_by"] = np.maximum(np.maximum(above, below), 0)
    bad = d["outside_by"] > 0.01

    print("Rows checked:", len(d))
    print("Average price outside [low, high] by more than 1%:", int(bad.sum()))
    print("\nShare of such rows by year:")
    print(bad.groupby(d["date"].dt.year).mean().round(4).to_string())

    cols = ["Symbol", "date", "low", "high", "adjClose", "volume", "value", "implied_price", "outside_by"]
    worst = d[bad].sort_values("outside_by", ascending=False)[cols]
    print("\n10 worst cases:")
    print(worst.head(10).to_string(index=False))
    worst.to_csv(OUT / "value_volume_violations.csv", index=False, encoding="utf-8-sig")


def check_returns(df: pd.DataFrame) -> None:
    """D. Daily returns against the exchange's reference price ('yesterday')."""
    section("D. DAILY RETURNS (close / yesterday - 1)")
    df = df.copy()
    df["prev_close"] = df.groupby("Symbol")["close"].shift(1)
    df["days_since_prev"] = df.groupby("Symbol")["date"].diff().dt.days
    # True when the reference price differs from the previous recorded close
    # (corporate action, trading halt reopening, or missing data)
    df["ref_adjusted"] = (df["yesterday"] / df["prev_close"] - 1).abs() > 0.001
    df["ret_ref"] = df["close"] / df["yesterday"].where(df["yesterday"] > 0) - 1
    r = df["ret_ref"].abs()

    print("Rows with a valid return:", int(r.notna().sum()))
    for t in [0.05, 0.10, 0.20, 0.40]:
        print(f"|return| > {t:.0%}: {int((r > t).sum())}")

    print("\nDays with |return| > 10%, by year:")
    print((r > 0.10).groupby(df["date"].dt.year).sum().to_string())

    print("\nRows where the reference price differs from the previous close:",
          int(df["ref_adjusted"].sum()))
    print("\nBig move (>10%) vs reference-price change:")
    print(pd.crosstab(
        (r > 0.10).rename("big_move"), df["ref_adjusted"].rename("ref_adjusted")
    ).to_string())

    print("\nRows more than 14 days after the previous record:",
          int((df["days_since_prev"] > 14).sum()))

    cols = ["Symbol", "date", "close", "yesterday", "prev_close",
            "ret_ref", "ref_adjusted", "days_since_prev"]
    big = df[r > 0.10].sort_values("ret_ref", key=lambda s: s.abs(), ascending=False)
    print("\n15 largest moves:")
    print(big[cols].head(15).to_string(index=False))
    big[cols].to_csv(OUT / "big_moves.csv", index=False, encoding="utf-8-sig")


def check_activity(df: pd.DataFrame) -> None:
    """E. Basic trading-activity sanity rules."""
    section("E. TRADING ACTIVITY SANITY")
    d = df[df["close"].notna()]
    print("volume == 0 but count > 0:", int(((d["volume"] == 0) & (d["count"] > 0)).sum()))
    print("value == 0 but volume > 0:", int(((d["value"] == 0) & (d["volume"] > 0)).sum()))
    more = d[d["count"] > d["volume"]]
    print("count (trades) > volume (shares):", len(more))
    if len(more):
        print(more[["Symbol", "date", "count", "volume", "value"]].head(10).to_string(index=False))


def check_odd_days(df: pd.DataFrame) -> None:
    """F. Rows on Thursday or Friday (normally non-trading days)."""
    section("F. ROWS ON THURSDAY / FRIDAY")
    odd = df[df["date"].dt.day_of_week.isin([3, 4])]
    if odd.empty:
        print("None")
        return
    print(odd.groupby("date").size().rename("rows").to_string())


def main() -> None:
    df = load_raw()
    check_ohlc(df)
    check_zeros(df)
    check_value_volume(df)
    check_returns(df)
    check_activity(df)
    check_odd_days(df)
    print(f"\nSaved tables to: {OUT}")


if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError as err:
        print(f"ERROR: {err}")