import sys
import numpy as np
import pandas as pd
from sqlalchemy import String, text

from db import engine

FEATURES = ["ret_lag1", "mom_5", "mom_20", "vol_20", "volume_ratio", "ind_net"]

def make_features(df):
    df = df.sort_values(["symbol", "trade_date"]).reset_index(drop=True)
    g = df.groupby("symbol")

    df["ret"] = df["adj_close"] / df["yesterday"].where(df["yesterday"] > 0) - 1
    prev_adj = g["adj_close"].shift(1)
    fake = (df["yesterday"] == 1000) & prev_adj.notna() & ((prev_adj - 1000).abs() > 100)
    df.loc[fake, "ret"] = df["adj_close"] / prev_adj - 1
    df.loc[g.cumcount() == 0, "ret"] = np.nan

    days = df["trade_date"].drop_duplicates().sort_values()
    day_no = pd.Series(np.arange(len(days)), index=pd.DatetimeIndex(days))
    missed = df["trade_date"].map(day_no).groupby(df["symbol"]).diff() - 1
    long_break = g["trade_date"].diff().dt.days > 14
    df["clean_return"] = df["ret"].notna() & ~(missed > 0) & ~long_break & df["close"].notna()
    df.loc[df["clean_return"] & (df["ret"].abs() > 0.30), "ret"] = np.nan

    df["log_ret"] = np.log1p(df["ret"])
    df["clean_ret"] = df["ret"].where(df["clean_return"])
    df["clean_num"] = df["clean_return"].astype(int)
    g = df.groupby("symbol")

    def rolling(column, window):
        return g[column].rolling(window)

    df["mom_5"] = rolling("log_ret", 5).sum().reset_index(level=0, drop=True)
    df["mom_20"] = rolling("log_ret", 20).sum().reset_index(level=0, drop=True)
    df["vol_20"] = g["clean_ret"].rolling(20, min_periods=10).std().reset_index(level=0, drop=True)
    df["ret_lag1"] = g["ret"].shift(1)
    df["volume_ratio"] = df["volume"] / rolling("volume", 20).mean().reset_index(level=0, drop=True)
    net = df["individual_buy_value"] - df["individual_sell_value"]
    df["ind_net"] = (net / df["value"].where(df["value"] > 0)).clip(-1, 1)

    # targets
    df["target_ret"] = g["ret"].shift(-1)
    df.loc[g["clean_return"].shift(-1) != True, "target_ret"] = np.nan
    df["target_up"] = np.where(df["target_ret"] > 0, 1, 0).astype(float)
    df.loc[df["target_ret"].isna(), "target_up"] = np.nan
    past5 = rolling("log_ret", 5).sum().reset_index(level=0, drop=True)
    clean5 = rolling("clean_num", 5).sum().reset_index(level=0, drop=True)
    df["target_5d"] = past5.groupby(df["symbol"]).shift(-5)
    df.loc[clean5.groupby(df["symbol"]).shift(-5) != 5, "target_5d"] = np.nan

    df["from_2010"] = (df["trade_date"] >= "2010-01-01").astype(int)
    columns = ["symbol", "trade_date", "from_2010"] + FEATURES + ["target_ret", "target_up", "target_5d"]
    return df[columns]


def main():
    prices = pd.read_sql("SELECT * FROM daily_prices", engine, parse_dates=["trade_date"])
    new = make_features(prices)
    old = pd.read_sql("SELECT * FROM features", engine, parse_dates=["trade_date"])

    both = old.merge(new, on=["symbol", "trade_date"], suffixes=("_old", "_new"))
    both = both[both["trade_date"] < old["trade_date"].max() - pd.Timedelta(days=14)]
    worst = 1.0
    for f in FEATURES:
        a = both[f + "_old"].astype(float)
        b = both[f + "_new"].astype(float)
        same = (((a - b).abs() < 1e-6) | (a.isna() & b.isna())).mean()
        worst = min(worst, same)
        print(f"{f}: {same:.2%} یکسان")
    print("ردیف‌های قدیم:", len(old), " ردیف‌های جدید:", len(new))

    if "--test" in sys.argv:
        return
    if worst < 0.99:
        print("اختلاف زیاد است، چیزی نوشته نشد.")
        return

    new.to_sql("features", engine, if_exists="replace", index=False,
               chunksize=5000, dtype={"symbol": String(20)})
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE features ADD PRIMARY KEY (symbol, trade_date)"))
    print("جدول features آپدیت شد")


if __name__ == "__main__":
    main()