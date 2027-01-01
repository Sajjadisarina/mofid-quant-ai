from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
import pandas as pd
from pathlib import Path

import joblib
import numpy as np

from db import engine

app = FastAPI(title="Mofid Quant AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "xgb_5d.joblib"
FEATURES = ["ret_lag1", "mom_5", "mom_20", "vol_20", "volume_ratio", "ind_net"]

try:
    model_5d = joblib.load(MODEL_PATH)
except Exception:
    model_5d = None

try:
    daily_models = joblib.load(MODEL_PATH.parent / "xgb_days.joblib")
except Exception:
    daily_models = []

@app.get("/")
def home():
    return {"message": "Mofid Quant AI is running"}


@app.get("/symbols")
def list_symbols():
    query = text("""
        SELECT symbol, MIN(trade_date) AS first_date,
               MAX(trade_date) AS last_date, COUNT(*) AS rows_count
        FROM daily_prices
        GROUP BY symbol
        ORDER BY symbol
    """)
    with engine.connect() as conn:
        rows = conn.execute(query).mappings().all()
    return [dict(r) for r in rows]


@app.get("/prices/{symbol}")
def get_prices(symbol: str, limit: int = 100):
    limit = min(limit, 6000)
    query = text("""
        SELECT trade_date, `open`, high, low, `close`, adj_close, volume, `value`
        FROM daily_prices
        WHERE symbol = :symbol
        ORDER BY trade_date DESC
        LIMIT :limit
    """)
    with engine.connect() as conn:
        rows = conn.execute(query, {"symbol": symbol, "limit": limit}).mappings().all()
    if not rows:
        raise HTTPException(status_code=404, detail="Symbol not found")
    return [dict(r) for r in reversed(rows)]

@app.get("/predictions/{symbol}")
def get_predictions(symbol: str, limit: int = 30):
    limit = min(limit, 500)
    query = text("""
        SELECT trade_date,
               ROUND((EXP(pred_5d) - 1) * 100, 2) AS predicted_change_pct,
               ROUND((EXP(actual_5d) - 1) * 100, 2) AS actual_change_pct
        FROM predictions_5d
        WHERE symbol = :symbol
        ORDER BY trade_date DESC
        LIMIT :limit
    """)
    with engine.connect() as conn:
        rows = conn.execute(query, {"symbol": symbol, "limit": limit}).mappings().all()
    if not rows:
        raise HTTPException(status_code=404, detail="No predictions for this symbol")
    return [dict(r) for r in reversed(rows)]


@app.get("/risk/{symbol}")
def get_risk(symbol: str, days: int = 250):
    days = min(max(days, 20), 2000)
    query = text("""
        SELECT trade_date, adj_close, yesterday
        FROM daily_prices
        WHERE symbol = :symbol AND yesterday > 0 AND adj_close IS NOT NULL
        ORDER BY trade_date DESC
        LIMIT :limit
    """)
    with engine.connect() as conn:
        rows = conn.execute(query, {"symbol": symbol, "limit": days}).mappings().all()
    if not rows:
        raise HTTPException(status_code=404, detail="Symbol not found")

    df = pd.DataFrame([dict(r) for r in rows]).sort_values("trade_date")
    df["ret"] = df["adj_close"] / df["yesterday"] - 1
    df = df[df["ret"].abs() <= 0.30]
    if len(df) < 5:
        raise HTTPException(status_code=400, detail="Not enough data")

    equity = (1 + df["ret"]).cumprod()
    drawdown = equity / equity.cummax() - 1

    return {
        "symbol": symbol,
        "days_used": int(len(df)),
        "from": df["trade_date"].iloc[0].strftime("%Y-%m-%d"),
        "to": df["trade_date"].iloc[-1].strftime("%Y-%m-%d"),
        "daily_volatility_pct": round(float(df["ret"].std() * 100), 3),
        "annual_volatility_pct": round(float(df["ret"].std() * (240 ** 0.5) * 100), 2),
        "total_return_pct": round(float(equity.iloc[-1] - 1) * 100, 2),
        "max_drawdown_pct": round(float(drawdown.min()) * 100, 2),
    }

@app.get("/forecast/{symbol}")
def get_forecast(symbol: str):
    if model_5d is None:
        raise HTTPException(status_code=503, detail="Model file not found")

    query = text("""
        SELECT f.trade_date, f.ret_lag1, f.mom_5, f.mom_20, f.vol_20,
               f.volume_ratio, f.ind_net, p.adj_close
        FROM features f
        JOIN daily_prices p ON p.symbol = f.symbol AND p.trade_date = f.trade_date
        WHERE f.symbol = :symbol
          AND f.ret_lag1 IS NOT NULL AND f.mom_5 IS NOT NULL AND f.mom_20 IS NOT NULL
          AND f.vol_20 IS NOT NULL AND f.volume_ratio IS NOT NULL
          AND f.ind_net IS NOT NULL AND p.adj_close IS NOT NULL
        ORDER BY f.trade_date DESC
        LIMIT 1
    """)
    with engine.connect() as conn:
        row = conn.execute(query, {"symbol": symbol}).mappings().first()
        market_last = conn.execute(text("SELECT MAX(trade_date) FROM daily_prices")).scalar()
        past = conn.execute(
            text("SELECT pred_5d, actual_5d FROM predictions_5d WHERE symbol = :symbol"),
            {"symbol": symbol},
        ).all()

    if row is None:
        raise HTTPException(status_code=404, detail="No recent data for this symbol")

    x = pd.DataFrame([[row[f] for f in FEATURES]], columns=FEATURES)
    pred = float(model_5d.predict(x)[0])
    last_price = float(row["adj_close"])

    low_err, high_err = -0.05, 0.05
    if len(past) >= 50:
        errors = np.array([r[1] - r[0] for r in past], dtype=float)
        low_err, high_err = np.quantile(errors, [0.1, 0.9])

    stale = (market_last - row["trade_date"]).days > 7

    days = []
    for model in daily_models:
        day_pred = float(model.predict(x)[0])
        days.append({"price": round(last_price * float(np.exp(day_pred)))})

    return {
        "symbol": symbol,
        "as_of": row["trade_date"].strftime("%Y-%m-%d"),
        "stale": bool(stale),
        "days": days,
        "last_price": round(last_price),
        "predicted_change_pct": round(float((np.exp(pred) - 1) * 100), 2),
        "predicted_price": round(last_price * float(np.exp(pred))),
        "low_change_pct": round(float((np.exp(pred + low_err) - 1) * 100), 2),
        "high_change_pct": round(float((np.exp(pred + high_err) - 1) * 100), 2),
        "low_price": round(last_price * float(np.exp(pred + low_err))),
        "high_price": round(last_price * float(np.exp(pred + high_err))),
    }

@app.get("/compare")
def compare(a: str, b: str, days: int = 250):
    days = min(max(days, 20), 1500)
    query = text("""
        SELECT trade_date, adj_close, yesterday
        FROM daily_prices
        WHERE symbol = :symbol AND yesterday > 0 AND adj_close IS NOT NULL
        ORDER BY trade_date DESC
        LIMIT :limit
    """)

    series = {}
    with engine.connect() as conn:
        for key, symbol in [("a", a), ("b", b)]:
            rows = conn.execute(query, {"symbol": symbol, "limit": days}).mappings().all()
            if not rows:
                raise HTTPException(status_code=404, detail="Symbol not found: " + symbol)
            df = pd.DataFrame([dict(r) for r in rows]).sort_values("trade_date")
            df["ret"] = df["adj_close"] / df["yesterday"] - 1
            df = df[df["ret"].abs() <= 0.30].copy()
            df[key] = (1 + df["ret"]).cumprod()
            series[key] = df[["trade_date", key]]

    both = series["a"].merge(series["b"], on="trade_date")
    if len(both) < 5:
        raise HTTPException(status_code=400, detail="Not enough common days")

    both["a"] = (both["a"] / both["a"].iloc[0] * 100).round(2)
    both["b"] = (both["b"] / both["b"].iloc[0] * 100).round(2)
    both["trade_date"] = both["trade_date"].dt.strftime("%Y-%m-%d")

    return {
        "a_change_pct": round(float(both["a"].iloc[-1]) - 100, 2),
        "b_change_pct": round(float(both["b"].iloc[-1]) - 100, 2),
        "rows": both.to_dict(orient="records"),
    }

def last_rows(days: int):
    query = text("""
        SELECT symbol, trade_date, adj_close, yesterday, `value`
        FROM (
            SELECT symbol, trade_date, adj_close, yesterday, `value`,
                   ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY trade_date DESC) AS rn
            FROM daily_prices
            WHERE yesterday > 0 AND adj_close IS NOT NULL
        ) AS t
        WHERE rn <= :days
        ORDER BY symbol, trade_date
    """)
    with engine.connect() as conn:
        rows = conn.execute(query, {"days": days}).mappings().all()
    data = pd.DataFrame([dict(r) for r in rows])
    data["ret"] = data["adj_close"] / data["yesterday"] - 1
    return data[data["ret"].abs() <= 0.30]


@app.get("/risk-table")
def risk_table(days: int = 250):
    data = last_rows(min(max(days, 20), 2000))
    result = []
    for symbol, df in data.groupby("symbol"):
        if len(df) < 20:
            continue
        equity = (1 + df["ret"]).cumprod()
        drawdown = equity / equity.cummax() - 1
        result.append({
            "symbol": symbol,
            "to": df["trade_date"].iloc[-1].strftime("%Y-%m-%d"),
            "annual_volatility_pct": round(float(df["ret"].std() * (240 ** 0.5) * 100), 2),
            "total_return_pct": round(float(equity.iloc[-1] - 1) * 100, 2),
            "max_drawdown_pct": round(float(drawdown.min()) * 100, 2),
            "var_95_pct": round(float(df["ret"].quantile(0.05) * 100), 2),
        })
    return result


@app.get("/ranking")
def ranking():
    if model_5d is None:
        raise HTTPException(status_code=503, detail="Model file not found")

    query = text("""
        SELECT * FROM (
            SELECT symbol, trade_date, ret_lag1, mom_5, mom_20, vol_20, volume_ratio, ind_net,
                   ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY trade_date DESC) AS rn
            FROM features
            WHERE ret_lag1 IS NOT NULL AND mom_5 IS NOT NULL AND mom_20 IS NOT NULL
              AND vol_20 IS NOT NULL AND volume_ratio IS NOT NULL AND ind_net IS NOT NULL
        ) AS t
        WHERE rn = 1
    """)
    with engine.connect() as conn:
        rows = conn.execute(query).mappings().all()
        market_last = conn.execute(text("SELECT MAX(trade_date) FROM daily_prices")).scalar()

    df = pd.DataFrame([dict(r) for r in rows])
    df = df[df["trade_date"].apply(lambda d: (market_last - d).days <= 7)].copy()

    df["pred"] = model_5d.predict(df[FEATURES].astype(float))
    liquidity = last_rows(20).groupby("symbol")["value"].mean().astype(float)
    df["liquidity"] = df["symbol"].map(liquidity)

    df["model_score"] = df["pred"].rank(pct=True) * 100
    df["momentum_score"] = df["mom_20"].astype(float).rank(pct=True) * 100
    df["calm_score"] = df["vol_20"].astype(float).rank(pct=True, ascending=False) * 100
    df["liquidity_score"] = df["liquidity"].rank(pct=True) * 100
    df["score"] = (0.4 * df["model_score"] + 0.3 * df["momentum_score"]
                   + 0.2 * df["calm_score"] + 0.1 * df["liquidity_score"])

    cols = ["symbol", "score", "model_score", "momentum_score", "calm_score", "liquidity_score"]
    return df.sort_values("score", ascending=False)[cols].round(1).to_dict(orient="records")


@app.get("/overview")
def overview():
    data = last_rows(250)
    last_date = data["trade_date"].max()
    today = data[data["trade_date"] == last_date].sort_values("ret", ascending=False)

    def to_list(df):
        return [{"symbol": r.symbol, "change_pct": round(float(r.ret) * 100, 2)} for r in df.itertuples()]

    average = data[data["trade_date"] >= last_date - pd.Timedelta(days=365)]
    growth = (1 + average.groupby("trade_date")["ret"].mean()).cumprod() * 100

    return {
        "date": last_date.strftime("%Y-%m-%d"),
        "traded": int(len(today)),
        "positive": int((today["ret"] > 0).sum()),
        "negative": int((today["ret"] < 0).sum()),
        "gainers": to_list(today[today["ret"] > 0].head(5)),
        "losers": to_list(today[today["ret"] < 0].tail(5).iloc[::-1]),
        "growth": [{"trade_date": d.strftime("%Y-%m-%d"), "value": round(float(v), 2)} for d, v in growth.items()],
    }

from datetime import datetime


@app.get("/live")
def get_live():
    query = text("""
        SELECT symbol, status, last_price, closing_price, yesterday_price,
               high_price, low_price, volume, `value`, trade_count,
               ind_buy_volume, ind_sell_volume, corp_buy_volume, corp_sell_volume,
               CAST(trade_time AS CHAR) AS trade_time, collected_at
        FROM live_snapshot
        ORDER BY symbol
    """)
    with engine.connect() as conn:
        rows = [dict(r) for r in conn.execute(query).mappings().all()]
    if not rows:
        raise HTTPException(status_code=404, detail="No live data yet")

    newest = max(r["collected_at"] for r in rows)
    age = int((datetime.now() - newest).total_seconds())

    for row in rows:
        # a stopped symbol may still hold old numbers, so hide them
        if row["status"] != "active":
            for key in row:
                if key not in ["symbol", "status", "collected_at"]:
                    row[key] = None

        last = row["last_price"]
        yesterday = row["yesterday_price"]
        row["change_pct"] = None
        if last and yesterday:
            row["change_pct"] = round((last / yesterday - 1) * 100, 2)

    return {
        "collected_at": newest,
        "age_seconds": age,
        "stale": age > 180,
        "rows": rows,
    }

from insights import router as insights_router
app.include_router(insights_router)

from report import router as report_router
app.include_router(report_router)
from assistant import router as assistant_router
app.include_router(assistant_router)