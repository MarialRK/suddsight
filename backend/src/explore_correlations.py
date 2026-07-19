"""
explore_correlations.py
Checks whether rainfall, NDVI, and elevation actually differ meaningfully
between flood and no-flood rows in the real dataset, before training models.
"""

import pandas as pd
import numpy as np

df = pd.read_csv("data/processed/final_training_dataset.csv")

print("=" * 60)
print("FEATURE COMPARISON: FLOOD vs NO-FLOOD")
print("=" * 60)

flood = df[df["flood"] == 1]
no_flood = df[df["flood"] == 0]

print("")
print("Sample sizes: flood =", len(flood), "| no_flood =", len(no_flood))
print("")

for col in ["rainfall_mm", "ndvi", "elevation_m", "rainfall_anomaly"]:
    flood_mean = flood[col].mean()
    no_flood_mean = no_flood[col].mean()
    flood_std = flood[col].std()
    no_flood_std = no_flood[col].std()
    print(f"--- {col} ---")
    print(f"  Flood=1:    mean={flood_mean:.3f}  std={flood_std:.3f}")
    print(f"  Flood=0:    mean={no_flood_mean:.3f}  std={no_flood_std:.3f}")
    print(f"  Difference: {flood_mean - no_flood_mean:.3f}")
    print("")

print("=" * 60)
print("CORRELATION WITH FLOOD (point-biserial via .corr())")
print("=" * 60)
print("")
numeric_cols = ["rainfall_mm", "ndvi", "elevation_m", "wet_season", "rainfall_anomaly", "flood"]
corr = df[numeric_cols].corr()["flood"].sort_values(ascending=False)
print(corr.to_string())

print("")
print("=" * 60)
print("FLOOD RATE BY WET/DRY SEASON")
print("=" * 60)
print("")
print(df.groupby("wet_season")["flood"].agg(["mean", "count"]).to_string())
