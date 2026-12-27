import datetime
import traceback

import pandas as pd

CSV_PATH = r"E:\project\mofid-quant-ai\data\raw\iran_stock_market_60_symbols.csv"

lines = []


def show(text):
    print(text)
    lines.append(str(text))


def clean(text):
    return str(text).replace("ي", "ی").replace("ك", "ک").strip()


try:
    from pytse_client.tsetmc_api import client
    from pytse_client.tsetmc_api.client_type import parse_client_type_all
    from pytse_client.tsetmc_api.market import parse_market_watch

    show(f"زمان اجرا: {datetime.datetime.now()}")

    symbols = pd.read_csv(CSV_PATH, usecols=["Symbol"])["Symbol"]
    my_symbols = {clean(s) for s in symbols}

    rows = parse_market_watch(client.api.call_market_watch())
    market = pd.DataFrame(rows)
    market["symbol"] = market["symbol"].map(clean)
    mine = market[market["symbol"].isin(my_symbols)]

    show(f"تعداد نماد پیدا شده: {mine['symbol'].nunique()} از {len(my_symbols)}")
    show(f"نمادهای پیدا نشده: {my_symbols - set(mine['symbol'])}")

    columns = ["symbol", "date", "time", "last_price", "closing_price", "volume"]
    show(mine[columns].head(10).to_string(index=False))

    investors = pd.DataFrame(parse_client_type_all(client.api.call_client_type_all()))
    count = investors["ins_code"].isin(mine["ins_code"]).sum()
    show(f"تعداد نماد دارای داده حقیقی/حقوقی: {count}")
    show("آزمایش موفق بود")

except Exception:
    show("خطا رخ داد:")
    show(traceback.format_exc())

with open("result.txt", "w", encoding="utf-8") as file:
    file.write("\n".join(lines))