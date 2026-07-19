"""
train_arima.py
Trains ARIMA as the classical statistical baseline, per the proposal's
Table 6 (minimum performance threshold). ARIMA works on a single
time series, so we model overall monthly flood rate across all counties
combined, then convert to a binary per-row prediction for fair comparison.
"""

import pandas as pd
import numpy as np
from statsmodels.tsa.arima.model import ARIMA
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
import pickle
import os

df = pd.read_csv("data/processed/final_training_dataset_v2_no_nan.csv")
df = df.sort_values(["year", "month"]).reset_index(drop=True)

print("=" * 60)
print("ARIMA TRAINING - real data, statistical baseline")
print("=" * 60)
print("")

# Build a single time series: monthly flood RATE (fraction of counties flooded that month)
monthly = df.groupby(["year", "month"])["flood"].mean().reset_index()
monthly = monthly.sort_values(["year", "month"]).reset_index(drop=True)
series = monthly["flood"]

print("Monthly flood-rate series length:", len(series))
print(series.to_string())
print("")

# Walk-forward validation: for each month, fit ARIMA on prior months, forecast next
predictions = []
actuals = []

MIN_TRAIN = 6  # need at least 6 months of history before forecasting

for i in range(MIN_TRAIN, len(series)):
    train_series = series[:i]
    try:
        model = ARIMA(train_series, order=(1, 0, 0))
        fitted = model.fit()
        forecast = fitted.forecast(steps=1).iloc[0]
    except Exception as e:
        forecast = train_series.mean()  # fallback if ARIMA fails to converge

    predictions.append(forecast)
    actuals.append(series.iloc[i])

pred_binary = [1 if p > 0.1 else 0 for p in predictions]  # threshold: >10% of counties flooded
actual_binary = [1 if a > 0.1 else 0 for a in actuals]

print("Walk-forward predictions vs actual flood-rate:")
for i, (p, a) in enumerate(zip(predictions, actuals)):
    print(f"  Step {i+1}: predicted={p:.3f} actual={a:.3f}")
print("")

if len(set(actual_binary)) > 1:
    acc = accuracy_score(actual_binary, pred_binary)
    prec = precision_score(actual_binary, pred_binary, zero_division=0)
    rec = recall_score(actual_binary, pred_binary, zero_division=0)
    f1 = f1_score(actual_binary, pred_binary, zero_division=0)
    try:
        auc = roc_auc_score(actual_binary, predictions)
    except Exception:
        auc = np.nan
else:
    acc = accuracy_score(actual_binary, pred_binary)
    prec = rec = f1 = auc = np.nan

print("=" * 60)
print("RESULTS (month-level, walk-forward)")
print("=" * 60)
print("Accuracy:", round(acc, 4))
print("Precision:", prec)
print("Recall:", rec)
print("F1:", f1)
print("AUC:", auc)
print("")
print("Confusion matrix:")
print(confusion_matrix(actual_binary, pred_binary))

# Fit final model on full series for reference/deployment
final_model = ARIMA(series, order=(1, 0, 0))
final_fitted = final_model.fit()

os.makedirs("models", exist_ok=True)
with open("models/arima_model.pkl", "wb") as f:
    pickle.dump(final_fitted, f)

summary = {"model": "ARIMA", "accuracy": acc, "precision": prec if prec == prec else 0, "recall": rec if rec == rec else 0, "f1": f1 if f1 == f1 else 0, "auc": auc if auc == auc else 0}
pd.DataFrame([summary]).to_csv("models/arima_results.csv", index=False)
print("")
print("Model saved to models/arima_model.pkl")
print("")
print("NOTE: ARIMA operates on a single aggregated time series (monthly")
print("flood rate across all counties), unlike the other five models which")
print("classify individual county-months. This matches its role in the")
print("proposal as a statistical 'minimum performance threshold' baseline,")
print("not a like-for-like spatiotemporal classifier.")