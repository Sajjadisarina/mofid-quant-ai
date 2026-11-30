from fastapi import FastAPI, HTTPException

app = FastAPI(title="Mofid Quant AI")

# Sample data only. Will be replaced with real data later.
SAMPLE_STOCKS = [
    {"symbol": "AAA", "name": "Sample Stock A", "score": 82, "risk": "low"},
    {"symbol": "BBB", "name": "Sample Stock B", "score": 67, "risk": "medium"},
    {"symbol": "CCC", "name": "Sample Stock C", "score": 45, "risk": "high"},
]


@app.get("/")
def home():
    return {"message": "Mofid Quant AI is running"}


@app.get("/stocks")
def list_stocks():
    return SAMPLE_STOCKS


@app.get("/stocks/{symbol}")
def get_stock(symbol: str):
    for stock in SAMPLE_STOCKS:
        if stock["symbol"] == symbol.upper():
            return stock
    raise HTTPException(status_code=404, detail="Stock not found")