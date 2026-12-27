import datetime
import os
import sys

os.environ["NO_PROXY"] = "tsetmc.com,cdn.tsetmc.com"

import numpy as np
import pandas as pd
import pytse_client as tse
from sqlalchemy import inspect, text

from db import engine

RENAME = {"date": "trade_date", "adjClose": "adj_close", "count": "trade_count"}


def backup():
    if not inspect(engine).has_table("daily_prices_backup"):
        with engine.begin() as conn:
            conn.execute(text("CREATE TABLE daily_prices_backup AS SELECT * FROM daily_prices"))
        print("پشتیبان daily_prices_backup ساخته شد")


def get_history(symbol):
    prices = next(iter(tse.download(symbols=symbol, adjust=False).values()))
    investors = tse.download_client_types_records(symbol)
    if investors:
        prices = prices.merge(next(iter(investors.values())), on="date", how="left")
    return prices.rename(columns=RENAME)


def save(df):
    columns = ", ".join(f"`{c}`" for c in df.columns)
    values = ", ".join(f":{c}" for c in df.columns)
    updates = ", ".join(f"`{c}`=COALESCE(VALUES(`{c}`), `{c}`)"
                        for c in df.columns if c not in ["symbol", "trade_date"])
    sql = f"INSERT INTO daily_prices ({columns}) VALUES ({values}) ON DUPLICATE KEY UPDATE {updates}"
    df = df.replace([np.inf, -np.inf], np.nan)
    rows = df.astype(object).where(df.notna(), None).to_dict(orient="records")
    with engine.begin() as conn:
        conn.execute(text(sql), rows)


def main():
    test_only = "--test" in sys.argv
    table_columns = [c["name"] for c in inspect(engine).get_columns("daily_prices")]
    with engine.connect() as conn:
        last_dates = conn.execute(text(
            "SELECT symbol, MAX(trade_date) FROM daily_prices GROUP BY symbol")).all()

    if not test_only:
        backup()

    now = datetime.datetime.now()
    failed = []
    for symbol, last_date in last_dates:
        try:
            df = get_history(symbol)
            df["symbol"] = symbol
            df = df[df["trade_date"] >= pd.Timestamp(last_date) - pd.Timedelta(days=7)]
            if now.hour < 15:
                df = df[df["trade_date"].dt.date < now.date()]
            df = df[[c for c in df.columns if c in table_columns]]

            if test_only:
                print(symbol, "آخرین روز دیتابیس:", last_date)
                print(df.tail().to_string(index=False))
                print("ستون‌هایی که پر نمی‌شوند:", set(table_columns) - set(df.columns))
                return
            if len(df):
                save(df)
            print(symbol, len(df), "ردیف")
        except Exception as error:
            failed.append(symbol)
            print(symbol, "خطا:", error)

    print("تمام شد. ناموفق:", failed)


if __name__ == "__main__":
    main()