from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error
from xgboost import XGBRegressor

root = Path(__file__).resolve().parents[1]
features = ["ret_lag1", "mom_5", "mom_20", "vol_20", "volume_ratio", "ind_net"]

df = pd.read_csv(root / "data" / "processed" / "features.csv")
df["date"] = pd.to_datetime(df["date"])
df = df.sort_values(["Symbol", "date"]).reset_index(drop=True)
df["log_ret"] = np.log1p(df["target_ret"])  # next day's return

# target_1 ... target_5 : total change from today until day h
total = 0
for h in range(1, 6):
    total = total + df.groupby("Symbol")["log_ret"].shift(-(h - 1))
    df[f"target_{h}"] = total

models = []
for h in range(1, 6):
    target = f"target_{h}"
    data = df[df["from_2010"] & df[target].notna()].dropna(subset=features)
    data = data.sort_values("date")
    train = data[data["date"] < "2023-04-17"]
    test = data[data["date"] >= "2023-04-24"]

    model = XGBRegressor(n_estimators=300, max_depth=3, learning_rate=0.03,
                         subsample=0.8, colsample_bytree=0.8, random_state=42)
    model.fit(train[features], train[target].clip(-0.3, 0.3))
    pred = model.predict(test[features])

    zero_error = mean_absolute_error(test[target], np.zeros(len(test)))
    error = mean_absolute_error(test[target], pred)
    direction = ((pred > 0) == (test[target] > 0)).mean()
    up_share = (test[target] > 0).mean()
    print(f"day {h}: zero={zero_error:.4f}  model={error:.4f}  direction={direction:.3f}  up_share={up_share:.3f}")
    models.append(model)

joblib.dump(models, root / "models" / "xgb_days.joblib")
print("saved models/xgb_days.joblib")