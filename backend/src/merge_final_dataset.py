"""
merge_final_dataset.py
Merges the real satellite feature table with OCHA flood event labels
to produce the final training dataset.
"""

import pandas as pd
import numpy as np

features = pd.read_csv("data/processed/features_real.csv")
events = pd.read_csv("data/processed/ocha_flood_events.csv")

features["county_lower"] = features["county"].str.lower()

flood_lookup = set()
for _, row in events.iterrows():
    county = row["county_matched"]
    year = int(row["year"])
    month = int(row["month"])
    for offset in [-1, 0, 1]:
        m = month + offset
        y = year
        if m == 0:
            m = 12
            y -= 1
        elif m == 13:
            m = 1
            y += 1
        flood_lookup.add((county, y, m))

def check_flood(row):
    return 1 if (row["county_lower"], row["year"], row["month"]) in flood_lookup else 0

features["flood"] = features.apply(check_flood, axis=1)
features = features.drop(columns=["county_lower"])

features.to_csv("data/processed/final_training_dataset.csv", index=False)

flood_count = features["flood"].sum()
no_flood_count = (features["flood"] == 0).sum()

print("=" * 60)
print("FINAL TRAINING DATASET CREATED")
print("=" * 60)
print("")
print("Total rows:", len(features))
print("Flood = 1:", flood_count)
print("Flood = 0:", no_flood_count)
print("")
print("Saved to: data/processed/final_training_dataset.csv")
print("")
print("Sample rows:")
print(features.head(10).to_string())
