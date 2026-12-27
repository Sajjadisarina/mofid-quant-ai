from functools import lru_cache
import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException
from numpy.lib.stride_tricks import sliding_window_view
from sqlalchemy import text

from db import engine

router = APIRouter()
W, H = 20, 5


@lru_cache(maxsize=1)
def load(version):
    query = text("""
        SELECT symbol, trade_date, adj_close, yesterday, volume, `value`,
               individual_buy_value, individual_sell_value
        FROM daily_prices
        WHERE yesterday > 0 AND adj_close IS NOT NULL
        ORDER BY symbol, trade_date
    """)
    df = pd.read_sql(query, engine, parse_dates=["trade_date"])
    df["ret"] = df["adj_close"] / df["yesterday"] - 1
    df = df[df["ret"].abs() <= 0.30].copy()
    df["log_ret"] = np.log1p(df["ret"])
    return df


def get_data():
    with engine.connect() as conn:
        version = tuple(conn.execute(text("SELECT COUNT(*), MAX(trade_date) FROM daily_prices")).one())
    return load(version)


def growth(log_returns):
    return [100.0] + [round(float(x), 2) for x in np.exp(np.cumsum(log_returns)) * 100]


def find_twins(data, symbol, count=30):
    own = data[data["symbol"] == symbol]
    if len(own) < W:
        return None
    now = own["log_ret"].to_numpy()[-W:]
    start = own["trade_date"].iloc[-W]
    shape = np.cumsum(now)

    found, all_future = [], []
    for name, df in data.groupby("symbol"):
        if len(df) < W + H:
            continue
        returns = df["log_ret"].to_numpy()
        dates = df["trade_date"].to_numpy()
        windows = sliding_window_view(returns, W + H)
        first, last_w = dates[:len(windows)], dates[W - 1:W - 1 + len(windows)]
        end = dates[W + H - 1:]
        ok = (end < np.datetime64(start)) & ((end - first) <= np.timedelta64(60, "D"))
        if not ok.any():
            continue
        windows, last_w = windows[ok], last_w[ok]
        distance = np.sqrt(((np.cumsum(windows[:, :W], axis=1) - shape) ** 2).mean(axis=1))
        future = windows[:, W:].sum(axis=1)
        all_future.append(future)
        for i in np.argsort(distance)[:200]:
            found.append((float(distance[i]), name, pd.Timestamp(last_w[i]), windows[i], float(future[i])))

    best, months = [], set()
    for item in sorted(found, key=lambda x: x[0]):
        month = item[2].strftime("%Y-%m")
        if month not in months:
            months.add(month)
            best.append(item)
        if len(best) == count:
            break
    if not best:
        return None

    future = np.array([b[4] for b in best])
    return {
        "matches": len(best),
        "up": int((future > 0).sum()),
        "median_pct": round(float(np.expm1(np.median(future))) * 100, 2),
        "normal_up_pct": round(float((np.concatenate(all_future) > 0).mean()) * 100, 1),
        "current": growth(now),
        "twins": [{"symbol": n, "date": d.strftime("%Y-%m-%d"), "path": growth(p)}
                  for _, n, d, p, _ in best[:5]],
    }


def fingerprint(data, symbol):
    df = data[data["symbol"] == symbol].copy()
    if len(df) < 60:
        return None
    total = df["log_ret"].rolling(H).sum()
    df["future"] = total.shift(-H)

    net = (df["individual_buy_value"] - df["individual_sell_value"]) / df["value"].where(df["value"] > 0)
    usual_volume = df["volume"].rolling(20).mean().shift(1)
    events = [
        ("همه‌ی روزها (برای مقایسه)", pd.Series(True, index=df.index)),
        ("رشد ۴٫۵٪ یا بیشتر در یک روز", df["ret"] >= 0.045),
        ("افت ۴٫۵٪ یا بیشتر در یک روز", df["ret"] <= -0.045),
        ("ورود زیاد پول حقیقی", net > 0.2),
        ("حجم بیش از ۳ برابر معمول", df["volume"] > 3 * usual_volume),
    ]
    result = []
    for title, mask in events:
        future = df.loc[mask, "future"].dropna()
        result.append({
            "title": title,
            "count": int(len(future)),
            "up_pct": round(float((future > 0).mean()) * 100, 1) if len(future) else None,
            "median_pct": round(float(np.expm1(future.median())) * 100, 2) if len(future) else None,
            "today": bool(mask.iloc[-1]),
        })
    return result


@router.get("/insights/{symbol}")
def get_insights(symbol: str):
    data = get_data()
    twin = find_twins(data, symbol)
    events = fingerprint(data, symbol)
    if twin is None and events is None:
        raise HTTPException(status_code=404, detail="Not enough data")
    return {"twin": twin, "fingerprint": events}