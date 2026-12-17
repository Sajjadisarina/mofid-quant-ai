from fastapi import FastAPI, HTTPException
from sqlalchemy import text
import pandas as pd

from db import engine

app = FastAPI(title="Mofid Quant AI")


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
    limit = min(limit, 1000)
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