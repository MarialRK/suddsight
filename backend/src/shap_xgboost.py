"""
shap_xgboost.py
Computes SHAP explainability for the XGBoost model — global feature
importance and local explanations for individual predictions, as
specified in the proposal (Section 3.6, 3.9; Lundberg & Lee 2017).
"""

import pandas as pd
import numpy as np
import shap
import pickle
import os

with open("models/xgboost_model.pkl", "rb") as f:
    model = pickle.load(f)
with open("models/xgboost_features.pkl", "rb") as f:
    FEATURES = pickle.load(f)

df = pd.read_csv("data/processed/final_training_dataset_v2_no_nan.csv")
X = df[FEATURES]

print("=" * 60)
print("SHAP EXPLAINABILITY - XGBoost")
print("=" * 60)
print("")

explainer = shap.TreeExplainer(model)
shap_values = explainer.shap_values(X)

print("GLOBAL FEATURE IMPORTANCE (mean |SHAP value|):")
mean_abs_shap = pd.Series(np.abs(shap_values).mean(axis=0), index=FEATURES).sort_values(ascending=False)
print(mean_abs_shap.to_string())
print("")

# Local explanation: pick one real flood case and one real no-flood case
flood_idx = df[df["flood"] == 1].index[0]
no_flood_idx = df[df["flood"] == 0].index[0]

print("=" * 60)
print("LOCAL EXPLANATION - a real FLOOD case")
print("=" * 60)
row = df.loc[flood_idx]
print(f"County: {row['county']}, Year-Month: {row['year']}-{row['month']}")
print("")
for feat, val, shap_val in zip(FEATURES, X.loc[flood_idx], shap_values[flood_idx]):
    direction = "increases" if shap_val > 0 else "decreases"
    print(f"  {feat} = {val:.3f}  ->  {direction} flood risk by {abs(shap_val):.4f}")
print(f"  Base rate (average prediction): {explainer.expected_value:.4f}")
print("")

print("=" * 60)
print("LOCAL EXPLANATION - a real NO-FLOOD case")
print("=" * 60)
row = df.loc[no_flood_idx]
print(f"County: {row['county']}, Year-Month: {row['year']}-{row['month']}")
print("")
for feat, val, shap_val in zip(FEATURES, X.loc[no_flood_idx], shap_values[no_flood_idx]):
    direction = "increases" if shap_val > 0 else "decreases"
    print(f"  {feat} = {val:.3f}  ->  {direction} flood risk by {abs(shap_val):.4f}")

os.makedirs("models", exist_ok=True)
mean_abs_shap.to_csv("models/shap_xgboost_importance.csv")
print("")
print("Saved global importance to models/shap_xgboost_importance.csv")