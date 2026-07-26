"""
plot_confusion_roc.py
Generates confusion matrix and ROC curve figures for XGBoost (deployed
model) and LSTM (best-performing model), using the same stratified
5-fold CV approach as the original training runs.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import os
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import confusion_matrix, roc_curve, auc
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier
from tensorflow import keras
from tensorflow.keras import layers

os.makedirs("figures", exist_ok=True)

FEATURES = ["rainfall_mm", "rainfall_60d_cumulative", "ndvi_lag1", "elevation_m", "dist_to_flood_history_km", "wet_season"]

# ============================================================
# XGBOOST: confusion matrix + ROC
# ============================================================
df = pd.read_csv("data/processed/final_training_dataset_v2_no_nan.csv")
X = df[FEATURES]
y = df["flood"]

skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
all_y_true, all_y_pred, all_y_proba = [], [], []

for train_idx, test_idx in skf.split(X, y):
    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
    neg, pos = (y_train == 0).sum(), (y_train == 1).sum()
    model = XGBClassifier(n_estimators=200, max_depth=4, learning_rate=0.05, scale_pos_weight=neg/pos, eval_metric="logloss", random_state=42)
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]
    all_y_true.extend(y_test.tolist())
    all_y_pred.extend(y_pred.tolist())
    all_y_proba.extend(y_proba.tolist())

cm = confusion_matrix(all_y_true, all_y_pred)
fig, ax = plt.subplots(figsize=(6, 5))
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', xticklabels=['No Flood', 'Flood'], yticklabels=['No Flood', 'Flood'], ax=ax)
ax.set_xlabel('Predicted', fontweight='bold')
ax.set_ylabel('Actual', fontweight='bold')
ax.set_title('XGBoost - Confusion Matrix (5-Fold CV, Pooled)', fontweight='bold')
plt.tight_layout()
plt.savefig("figures/xgboost_confusion_matrix.png", dpi=300)
plt.close()
print("Saved: figures/xgboost_confusion_matrix.png")

fpr, tpr, _ = roc_curve(all_y_true, all_y_proba)
roc_auc = auc(fpr, tpr)
fig, ax = plt.subplots(figsize=(6, 6))
ax.plot(fpr, tpr, color='#0ea5e9', linewidth=2, label=f'XGBoost (AUC = {roc_auc:.3f})')
ax.plot([0, 1], [0, 1], 'k--', label='Random (AUC = 0.5)')
ax.set_xlabel('False Positive Rate', fontweight='bold')
ax.set_ylabel('True Positive Rate', fontweight='bold')
ax.set_title('XGBoost - ROC Curve', fontweight='bold')
ax.legend()
plt.tight_layout()
plt.savefig("figures/xgboost_roc.png", dpi=300)
plt.close()
print("Saved: figures/xgboost_roc.png")

# ============================================================
# LSTM: confusion matrix + ROC (sequence-based)
# ============================================================
df2 = df.sort_values(["county", "year", "month"]).reset_index(drop=True)
SEQ_LEN = 3
sequences, labels = [], []
for county, group in df2.groupby("county"):
    group = group.sort_values(["year", "month"]).reset_index(drop=True)
    feat_matrix = group[FEATURES].values
    flood_labels = group["flood"].values
    for i in range(len(group) - SEQ_LEN):
        sequences.append(feat_matrix[i:i+SEQ_LEN])
        labels.append(flood_labels[i+SEQ_LEN])

Xs = np.array(sequences)
ys = np.array(labels)

skf2 = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
lstm_true, lstm_pred, lstm_proba = [], [], []

for train_idx, test_idx in skf2.split(Xs, ys):
    X_train, X_test = Xs[train_idx], Xs[test_idx]
    y_train, y_test = ys[train_idx], ys[test_idx]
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
    pos, neg = y_train.sum(), len(y_train) - y_train.sum()
    model.compile(optimizer="adam", loss="binary_crossentropy", metrics=["accuracy"])
    model.fit(X_train_flat, y_train, epochs=30, batch_size=8, verbose=0, class_weight={0: 1.0, 1: neg/pos if pos > 0 else 1.0})

    y_proba = model.predict(X_test_flat, verbose=0).flatten()
    y_pred = (y_proba > 0.5).astype(int)
    lstm_true.extend(y_test.tolist())
    lstm_pred.extend(y_pred.tolist())
    lstm_proba.extend(y_proba.tolist())

cm2 = confusion_matrix(lstm_true, lstm_pred)
fig, ax = plt.subplots(figsize=(6, 5))
sns.heatmap(cm2, annot=True, fmt='d', cmap='Purples', xticklabels=['No Flood', 'Flood'], yticklabels=['No Flood', 'Flood'], ax=ax)
ax.set_xlabel('Predicted', fontweight='bold')
ax.set_ylabel('Actual', fontweight='bold')
ax.set_title('LSTM - Confusion Matrix (5-Fold CV, Pooled)', fontweight='bold')
plt.tight_layout()
plt.savefig("figures/lstm_confusion_matrix.png", dpi=300)
plt.close()
print("Saved: figures/lstm_confusion_matrix.png")

fpr2, tpr2, _ = roc_curve(lstm_true, lstm_proba)
roc_auc2 = auc(fpr2, tpr2)
fig, ax = plt.subplots(figsize=(6, 6))
ax.plot(fpr2, tpr2, color='#8b5cf6', linewidth=2, label=f'LSTM (AUC = {roc_auc2:.3f})')
ax.plot([0, 1], [0, 1], 'k--', label='Random (AUC = 0.5)')
ax.set_xlabel('False Positive Rate', fontweight='bold')
ax.set_ylabel('True Positive Rate', fontweight='bold')
ax.set_title('LSTM - ROC Curve', fontweight='bold')
ax.legend()
plt.tight_layout()
plt.savefig("figures/lstm_roc.png", dpi=300)
plt.close()
print("Saved: figures/lstm_roc.png")

print("\nAll figures generated successfully.")