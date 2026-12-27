from pathlib import Path

import joblib
import pandas as pd
from sqlalchemy import text

from db import engine

FEATURES = ["ret_lag1", "mom_5", "mom_20", "vol_20", "volume_ratio", "ind_net"]


def main():
    model = joblib.load(Path(__file__).resolve().parents[1] / "models" / "xgb_5d.joblib")

    query = """
        SELECT f.symbol, f.trade_date, f.ret_lag1, f.mom_5, f.mom_20, f.vol_20,
               f.volume_ratio, f.ind_net, f.target_5d
        FROM features f
        LEFT JOIN predictions_5d p
          ON p.symbol = f.symbol AND p.trade_date = f.trade_date
        WHERE p.symbol IS NULL AND f.trade_date >= '2023-04-24'
          AND f.target_5d IS NOT NULL
    """
    df = pd.read_sql(text(query), engine).dropna(subset=FEATURES)
    if df.empty:
        print("پیش‌بینی جدیدی لازم نیست")
        return

    df["pred_5d"] = model.predict(df[FEATURES].astype(float))
    df["actual_5d"] = df["target_5d"]
    new = df[["symbol", "trade_date", "pred_5d", "actual_5d"]]
    new.to_sql("predictions_5d", engine, if_exists="append", index=False)
    print(len(new), "پیش‌بینی اضافه شد. آخرین تاریخ:", new["trade_date"].max())


if __name__ == "__main__":
    main()