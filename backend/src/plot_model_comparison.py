"""
plot_model_comparison.py
Generates a grouped bar chart comparing all 6 models across
Accuracy, Precision, Recall, F1, and AUC - using the already-saved
results CSVs, no retraining needed.
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os

MODELS = ["xgboost", "random_forest", "svm", "lstm", "gru", "arima"]
LABELS = ["XGBoost", "Random Forest", "SVM", "LSTM", "GRU", "ARIMA"]

results = []
for m in MODELS:
    df = pd.read_csv(f"models/{m}_results.csv")
    results.append(df.iloc[0])

combined = pd.DataFrame(results)
combined["model"] = LABELS

metrics = ["accuracy", "precision", "recall", "f1", "auc"]
metric_labels = ["Accuracy", "Precision", "Recall", "F1-Score", "AUC-ROC"]

x = np.arange(len(LABELS))
width = 0.15

fig, ax = plt.subplots(figsize=(13, 7))
colors = ['#0ea5e9', '#22c55e', '#f59e0b', '#ef4444', '#8b5cf6']

for i, (metric, label) in enumerate(zip(metrics, metric_labels)):
    ax.bar(x + i * width, combined[metric], width, label=label, color=colors[i])

ax.set_xlabel('Model', fontsize=12, fontweight='bold')
ax.set_ylabel('Score', fontsize=12, fontweight='bold')
ax.set_title('SuddSight: Model Performance Comparison (Real Data, Stratified 5-Fold CV)', fontsize=14, fontweight='bold')
ax.set_xticks(x + width * 2)
ax.set_xticklabels(LABELS)
ax.legend(loc='upper right', ncol=5)
ax.set_ylim(0, 1.05)
ax.grid(axis='y', alpha=0.3)

plt.tight_layout()
os.makedirs("figures", exist_ok=True)
plt.savefig("figures/model_comparison.png", dpi=300, bbox_inches='tight')
print("Saved: figures/model_comparison.png")

print("\nSummary table:")
print(combined[["model"] + metrics].to_string(index=False))