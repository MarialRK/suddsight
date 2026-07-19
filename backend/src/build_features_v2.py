"""
build_features_v2.py
Enhanced feature engineering addressing issues found in exploratory analysis:
- Lagged NDVI (prior month) instead of concurrent-month NDVI
- 60-day cumulative rainfall instead of noisy small-sample anomaly
- Distance to nearest historical flood location (from real OCHA events)
"""

import pandas as pd
import numpy as np
import sys
import os
from math import radians, sin, cos, sqrt, atan2

sys.path.append(os.path.join(os.path.dirname(__file__)))
from config import COUNTIES

features = pd.read_csv("data/processed/features_real.csv")
events = pd.read_csv("data/processed/ocha_flood_events.csv")

features = features.sort_values(["county", "year", "month"]).reset_index(drop=True)

# --- Fix 1: Lagged NDVI (previous month, per county) ---
features["ndvi_lag1"] = features.groupby("county")["ndvi"].shift(1)

# --- Fix 2: 60-day (2-month) cumulative rainfall, per county ---
features["rainfall_prev1"] = features.groupby("county")["rainfall_mm"].shift(1)
features["rainfall_60d_cumulative"] = features["rainfall_mm"] + features["rainfall_prev1"].fillna(0)

# --- Fix 3: Distance to nearest historical flood county (using county centroids as proxy) ---
county_coords = {c["name"].lower(): (c["lat"], c["lon"]) for c in COUNTIES}
flooded_counties = set(events["county_matched"].unique())

def haversine(lat1, lon1, lat2, lon2):
    R = 6371  # km
    dlat, dlon = radians(lat2 - lat1), radians(lon2 - lon1)
    a = sin(dlat/2)**2 + cos(radians(lat1))*cos(radians(lat2))*sin(dlon/2)**2
    return 2 * R * atan2(sqrt(a), sqrt(1-a))

def distance_to_nearest_flood_history(county_name):
    county_name = county_name.lower()
    if county_name not in county_coords:
        return np.nan
    lat1, lon1 = county_coords[county_name]
    others = [c for c in flooded_counties if c != county_name]
    if not others:
        return 0.0
    dists = [haversine(lat1, lon1, *county_coords[c]) for c in others if c in county_coords]
    return min(dists) if dists else np.nan

features["dist_to_flood_history_km"] = features["county"].apply(distance_to_nearest_flood_history)

# --- Merge flood labels (same +/-1 month logic as before) ---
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
            m, y = 12, y - 1
        elif m == 13:
            m, y = 1, y + 1
        flood_lookup.add((county, y, m))

def check_flood(row):
    return 1 if (row["county_lower"], row["year"], row["month"]) in flood_lookup else 0

features["flood"] = features.apply(check_flood, axis=1)
features = features.drop(columns=["county_lower", "rainfall_prev1"])

# Drop rows with no lag available (first month per county has no prior month)
features_clean = features.dropna(subset=["ndvi_lag1"]).reset_index(drop=True)

features.to_csv("data/processed/final_training_dataset_v2.csv", index=False)
features_clean.to_csv("data/processed/final_training_dataset_v2_no_nan.csv", index=False)

print("=" * 60)
print("ENHANCED FEATURE TABLE CREATED")
print("=" * 60)
print("")
print("Full dataset rows:", len(features))
print("Rows after dropping first-month-per-county (no lag):", len(features_clean))
print("Flood=1 in clean set:", features_clean["flood"].sum())
print("")
print("New correlations with flood:")
cols = ["rainfall_mm", "rainfall_60d_cumulative", "ndvi", "ndvi_lag1", "dist_to_flood_history_km", "wet_season", "flood"]
print(features_clean[cols].corr()["flood"].sort_values(ascending=False).to_string())
