"""
train_lstm.py
Trains an LSTM on real Sudd flood data, reshaped into 3-month sequences
per county so the model has actual temporal context to learn from.
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
from tensorflow import keras
from tensorflow.keras import layers
import pickle
import os

df = pd.read_csv("data/processed/final_training_dataset_v2_no_nan.csv")
df = df.sort_values(["county", "year", "month"]).reset_index(drop=True)

FEATURES = ["rainfall_mm", "rainfall_60d_cumulative", "ndvi_lag1", "elevation_m", "dist_to_flood_history_km", "wet_season"]
TARGET = "flood"
SEQ_LEN = 3

print("=" * 60)
print("LSTM TRAINING - real data, 3-month sequences per county")
print("=" * 60)
print("")

sequences = []
labels = []

for county, group in df.groupby("county"):
    group = group.sort_values(["year", "month"]).reset_index(drop=True)
    feat_matrix = group[FEATURES].values
    flood_labels = group[TARGET].values

    for i in range(len(group) - SEQ_LEN):
        seq = feat_matrix[i:i+SEQ_LEN]
        label = flood_labels[i+SEQ_LEN]
        sequences.append(seq)
        labels.append(label)

X = np.array(sequences)
y = np.array(labels)

print("Total sequences:", len(X), "| Flood=1:", y.sum())
print("Sequence shape:", X.shape, "(samples, timesteps, features)")
print("")

skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

fold_metrics = []
all_y_true = []
all_y_pred = []

for fold, (train_idx, test_idx) in enumerate(skf.split(X, y), 1):
    X_train, X_test = X[train_idx], X[test_idx]
    y_train, y_test = y[train_idx], y[test_idx]

    n_samples, n_steps, n_feat = X_train.shape
    scaler = StandardScaler()
    X_train_flat = scaler.fit_transform(X_train.reshape(-1, n_feat)).reshape(n_samples, n_steps, n_feat)
    X_test_flat = scaler.transform(X_test.reshape(-1, n_feat)).reshape(X_test.shape[0], n_steps, n_feat)

    model = keras.Sequential([
        layers.Input(shape=(SEQ_LEN, len(FEATURES))),
        layers.LSTM(16, activation="tanh"),
        layers.Dense(8, activation="relu"),
        layers.Dense(1, activation="sigmoid")
    ])

    pos = y_train.sum()
    neg = len(y_train) - pos
    class_weight = {0: 1.0, 1: neg/pos if pos > 0 else 1.0}

    model.compile(optimizer="adam", loss="binary_crossentropy", metrics=["accuracy"])
    model.fit(X_train_flat, y_train, epochs=30, batch_size=8, verbose=0, class_weight=class_weight)

    y_proba = model.predict(X_test_flat, verbose=0).flatten()
    y_pred = (y_proba > 0.5).astype(int)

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

# Final model trained on all data
n_samples, n_steps, n_feat = X.shape
final_scaler = StandardScaler()
X_scaled = final_scaler.fit_transform(X.reshape(-1, n_feat)).reshape(n_samples, n_steps, n_feat)

final_model = keras.Sequential([
    layers.Input(shape=(SEQ_LEN, len(FEATURES))),
    layers.LSTM(16, activation="tanh"),
    layers.Dense(8, activation="relu"),
    layers.Dense(1, activation="sigmoid")
])
pos = y.sum()
neg = len(y) - pos
final_model.compile(optimizer="adam", loss="binary_crossentropy", metrics=["accuracy"])
final_model.fit(X_scaled, y, epochs=30, batch_size=8, verbose=0, class_weight={0: 1.0, 1: neg/pos})

os.makedirs("models", exist_ok=True)
final_model.save("models/lstm_model.keras")
with open("models/lstm_scaler.pkl", "wb") as f:
    pickle.dump(final_scaler, f)
with open("models/lstm_features.pkl", "wb") as f:
    pickle.dump(FEATURES, f)

summary = {"model": "LSTM", "accuracy": metrics_df["accuracy"].mean(), "precision": metrics_df["precision"].mean(), "recall": metrics_df["recall"].mean(), "f1": metrics_df["f1"].mean(), "auc": metrics_df["auc"].mean()}
pd.DataFrame([summary]).to_csv("models/lstm_results.csv", index=False)
print("")
print("Model saved to models/lstm_model.keras")