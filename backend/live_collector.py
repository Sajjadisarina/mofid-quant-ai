import datetime
import os
import time
from pathlib import Path

os.environ["NO_PROXY"] = "tsetmc.com,cdn.tsetmc.com"

import pandas as pd
from pytse_client.tsetmc_api import client
from pytse_client.tsetmc_api.client_type import parse_client_type_all
from pytse_client.tsetmc_api.market import parse_market_watch
from sqlalchemy import text

from db import engine

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "data" / "raw" / "iran_stock_market_60_symbols.csv"

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS live_snapshot (
    symbol VARCHAR(30) PRIMARY KEY,
    status VARCHAR(20) NOT NULL,
    last_price BIGINT, closing_price BIGINT, yesterday_price BIGINT,
    first_price BIGINT, high_price BIGINT, low_price BIGINT,
    volume BIGINT, value BIGINT, trade_count BIGINT,
    best_buy_price BIGINT, best_sell_price BIGINT,
    ind_buy_volume BIGINT, ind_sell_volume BIGINT,
    corp_buy_volume BIGINT, corp_sell_volume BIGINT,
    trade_time TIME,
    collected_at DATETIME NOT NULL
) CHARACTER SET utf8mb4
"""

PRICE_FIELDS = ["last_price", "closing_price", "yesterday_price", "first_price",
                "high_price", "low_price", "volume", "value", "trade_count",
                "best_buy_price", "best_sell_price"]
INVESTOR_FIELDS = ["ind_buy_volume", "ind_sell_volume",
                   "corp_buy_volume", "corp_sell_volume"]


def clean(name):
    return str(name).replace("ي", "ی").replace("ك", "ک").strip()


def save(row):
    columns = ", ".join(row)
    values = ", ".join(f":{key}" for key in row)
    updates = ", ".join(f"{key}=VALUES({key})" for key in row if key != "symbol")
    sql = (f"INSERT INTO live_snapshot ({columns}) VALUES ({values}) "
           f"ON DUPLICATE KEY UPDATE {updates}")
    with engine.begin() as connection:
        connection.execute(text(sql), row)


def collect(symbols):
    market = parse_market_watch(client.api.call_market_watch())
    investors = parse_client_type_all(client.api.call_client_type_all())
    market_by_symbol = {clean(item.symbol): item for item in market}
    investors_by_code = {item.ins_code: item for item in investors}
    now = datetime.datetime.now()
    found = 0

    for symbol in symbols:
        item = market_by_symbol.get(clean(symbol))
        row = {"symbol": symbol, "collected_at": now}
        if item is None:
            row["status"] = "unavailable"
        else:
            found += 1
            row["status"] = "active"
            row["trade_time"] = item.time
            for field in PRICE_FIELDS:
                row[field] = getattr(item, field)
            investor = investors_by_code.get(item.ins_code)
            if investor:
                row["ind_buy_volume"] = investor.individual_buy_volume
                row["ind_sell_volume"] = investor.individual_sell_volume
                row["corp_buy_volume"] = investor.corporate_buy_volume
                row["corp_sell_volume"] = investor.corporate_sell_volume
        save(row)

    print(now.strftime("%H:%M:%S"), f"ذخیره شد: {found} از {len(symbols)} نماد")


def main():
    symbols = pd.read_csv(CSV_PATH, usecols=["Symbol"])["Symbol"].unique()
    with engine.begin() as connection:
        connection.execute(text(CREATE_TABLE))

    while True:
        try:
            collect(symbols)
        except Exception as error:
            print("خطا:", error)
        time.sleep(60)


if __name__ == "__main__":
    main()