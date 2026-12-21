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
    allow_methods=["GET"],
    allow_headers=["*"],
)
MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "xgb_5d.joblib"
FEATURES = ["ret_lag1", "mom_5", "mom_20", "vol_20", "volume_ratio", "ind_net"]

try:
    model_5d = joblib.load(MODEL_PATH)
except Exception:
    model_5d = None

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
    df = df[df["ret"].abs() <= 0.30]    # skip a few extreme or suspicious days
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

    # the model predicts the log change over the next 5 trading days
    x = pd.DataFrame([[row[f] for f in FEATURES]], columns=FEATURES)
    pred = float(model_5d.predict(x)[0])
    last_price = float(row["adj_close"])

    # typical past errors of the model on this symbol: where 80% of them fell
    low_err, high_err = -0.05, 0.05
    if len(past) >= 50:
        errors = np.array([r[1] - r[0] for r in past], dtype=float)
        low_err, high_err = np.quantile(errors, [0.1, 0.9])

    stale = (market_last - row["trade_date"]).days > 7

    return {
        "symbol": symbol,
        "as_of": row["trade_date"].strftime("%Y-%m-%d"),
        "stale": bool(stale),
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
            df = df[df["ret"].abs() <= 0.30].copy()     # skip suspicious days
            df[key] = (1 + df["ret"]).cumprod()
            series[key] = df[["trade_date", key]]

    both = series["a"].merge(series["b"], on="trade_date")   # only days both traded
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