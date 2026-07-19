"""
train_svm.py
Trains SVM using stratified 5-fold cross-validation, same setup as
XGBoost and Random Forest for fair comparison. SVM needs feature
scaling (unlike tree-based models), which is included here.
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import StratifiedKFold
from sklearn.svm import SVC
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
import pickle
import os

df = pd.read_csv("data/processed/final_training_dataset_v2_no_nan.csv")

FEATURES = ["rainfall_mm", "rainfall_60d_cumulative", "ndvi_lag1", "elevation_m", "dist_to_flood_history_km", "wet_season"]
TARGET = "flood"

X = df[FEATURES]
y = df[TARGET]

print("=" * 60)
print("SVM TRAINING - real data, stratified 5-fold CV")
print("=" * 60)
print("")
print("Total rows:", len(df), "| Flood=1:", y.sum())
print("")

skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

fold_metrics = []
all_y_true = []
all_y_pred = []

for fold, (train_idx, test_idx) in enumerate(skf.split(X, y), 1):
    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    model = SVC(kernel="rbf", C=1.0, gamma="scale", probability=True, class_weight="balanced", random_state=42)
    model.fit(X_train_scaled, y_train)
    y_pred = model.predict(X_test_scaled)
    y_proba = model.predict_proba(X_test_scaled)[:, 1]

    all_y_true.extend(y_test.tolist())
    all_y_pred.extend(y_pred.tolist())

    acc = accuracy_score(y_test, y_pred)
    prec = precision_score(y_test, y_pred, zero_division=0)
    rec = recall_score(y_test, y_pred, zero_division=0)
    f1 = f1_score(y_test, y_pred, zero_division=0)
    auc = roc_auc_score(y_test, y_proba) if len(set(y_test)) > 1 else np.nan

    fold_metrics.append({"fold": fold, "accuracy": acc, "precision": prec, "recall": rec, "f1": f1, "auc": auc})
    print("Fold", fold, ": acc=", round(acc,3), " f1=", round(f1,3), " recall=", round(rec,3))

metrics_df = pd.DataFrame(fold_metrics)
print("")
print("=" * 60)
print("AVERAGE ACROSS 5 FOLDS")
print("=" * 60)
for col in ["accuracy", "precision", "recall", "f1", "auc"]:
    print(col, ":", round(metrics_df[col].mean(),4), "+/-", round(metrics_df[col].std(),4))

print("")
print("Combined confusion matrix (all folds pooled):")
print(confusion_matrix(all_y_true, all_y_pred))

# Final model trained on all data (with its own scaler)
final_scaler = StandardScaler()
X_scaled_all = final_scaler.fit_transform(X)
final_model = SVC(kernel="rbf", C=1.0, gamma="scale", probability=True, class_weight="balanced", random_state=42)
final_model.fit(X_scaled_all, y)

os.makedirs("models", exist_ok=True)
with open("models/svm_model.pkl", "wb") as f:
    pickle.dump(final_model, f)
with open("models/svm_scaler.pkl", "wb") as f:
    pickle.dump(final_scaler, f)
with open("models/svm_features.pkl", "wb") as f:
    pickle.dump(FEATURES, f)

summary = {"model": "SVM", "accuracy": metrics_df["accuracy"].mean(), "precision": metrics_df["precision"].mean(), "recall": metrics_df["recall"].mean(), "f1": metrics_df["f1"].mean(), "auc": metrics_df["auc"].mean()}
pd.DataFrame([summary]).to_csv("models/svm_results.csv", index=False)
print("")
print("Model saved to models/svm_model.pkl")