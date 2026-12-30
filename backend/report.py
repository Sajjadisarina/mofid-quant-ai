import pandas as pd
from fastapi import APIRouter, HTTPException
from sqlalchemy import text
from db import engine
router = APIRouter()

def build_report(df):
    df = df[df["yesterday"] > 0].reset_index(drop=True)
    df["ret"] = df["adj_close"] / df["yesterday"] - 1
    df = df[df["ret"].abs() <= 0.30]
    usual = df.sort_values("trade_date").groupby("symbol")["volume"].transform(
        lambda v: v.shift(1).rolling(20, min_periods=10).mean())
    df["volume_ratio"] = df["volume"] / usual

    counts = df.groupby("trade_date").size()
    full_days = counts[counts >= 30]
    if len(full_days) < 2:
        return None
    day, before = full_days.index[-1], full_days.index[-2]
    today = df[df["trade_date"] == day].sort_values("ret", ascending=False)
    last = df[df["trade_date"] == before]

    positive = int((today["ret"] > 0).sum())
    negative = int((today["ret"] < 0).sum())
    average = float(today["ret"].mean()) * 100

    investors = today.dropna(subset=["individual_buy_value", "individual_sell_value"])
    net = float((investors["individual_buy_value"] - investors["individual_sell_value"]).sum()) / 1e10

    def names(rows):
        return "، ".join(f"{r.symbol} ({r.ret * 100:+.1f}٪)" for r in rows.itertuples())

    unusual = today[today["volume_ratio"] > 3]["symbol"].tolist()
    facts = [
        f"از {len(today)} نماد، {positive} نماد مثبت و {negative} نماد منفی بودند.",
        f"میانگین تغییر قیمت {average:+.2f}٪ بود (روز معاملاتی قبل: {last['ret'].mean() * 100:+.2f}٪).",
        f"بیشترین رشد: {names(today[today['ret'] > 0].head(3)) or 'هیچ'}.",
        f"بیشترین افت: {names(today[today['ret'] < 0].tail(3).iloc[::-1]) or 'هیچ'}.",
        f"خالص خرید حقیقی‌ها: {net:+,.0f} میلیارد تومان (بر اساس {len(investors)} نماد).",
        "حجم بیش از ۳ برابر معمول: " + ("، ".join(unusual) if unusual else "هیچ نمادی") + ".",
    ]

    if positive > 1.5 * negative:
        mood = "بیشتر نمادها مثبت بودند و فضای روز رو به رشد بود."
    elif negative > 1.5 * positive:
        mood = "بیشتر نمادها منفی بودند و فضای روز رو به افت بود."
    else:
        mood = "نمادهای مثبت و منفی به هم نزدیک بودند و بازار جهت یک‌دستی نداشت."
    money = ("پول حقیقی در مجموع وارد این نمادها شد." if net > 0
             else "پول حقیقی در مجموع از این نمادها خارج شد.")

    return {"date": day.strftime("%Y-%m-%d"), "facts": facts, "interpretation": [mood, money]}


@router.get("/report")
def get_report():
    query = text("""
        SELECT symbol, trade_date, adj_close, yesterday, volume,
               individual_buy_value, individual_sell_value
        FROM daily_prices
        WHERE trade_date >= (SELECT DATE_SUB(MAX(trade_date), INTERVAL 90 DAY) FROM daily_prices)
    """)
    report = build_report(pd.read_sql(query, engine, parse_dates=["trade_date"]))
    if report is None:
        raise HTTPException(status_code=404, detail="Not enough data")
    return report