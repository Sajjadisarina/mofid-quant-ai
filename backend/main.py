from fastapi import FastAPI, HTTPException
from sqlalchemy import text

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