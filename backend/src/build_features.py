"""
build_features.py
Extracts CHIRPS rainfall, MODIS NDVI, and SRTM elevation values at each
county location, for each month, into one combined feature table.
"""

import rasterio
import pandas as pd
import numpy as np
import glob
import os
import re
import sys
from datetime import datetime

sys.path.append(os.path.join(os.path.dirname(__file__)))
from config import COUNTIES

CHIRPS_DIR = "data/processed/chirps_clipped"
MODIS_DIR = "data/raw/modis"
SRTM_PATH = "data/raw/srtm/sudd_elevation.tif"
OUTPUT_PATH = "data/processed/features_real.csv"

def sample_raster_at_point(raster_path, lat, lon):
    with rasterio.open(raster_path) as src:
        row, col = src.index(lon, lat)
        window = ((row, row + 1), (col, col + 1))
        data = src.read(1, window=window)
        if data.size == 0:
            return np.nan
        value = data[0, 0]
        if value == src.nodata:
            return np.nan
        return float(value)

def get_chirps_month_files():
    files = glob.glob(os.path.join(CHIRPS_DIR, "chirps-v3.0.*.tif"))
    result = {}
    for f in files:
        match = re.search(r"chirps-v3\.0\.(\d{4})\.(\d{2})\.tif", os.path.basename(f))
        if match:
            year, month = int(match.group(1)), int(match.group(2))
            result[(year, month)] = f
    return result

def get_modis_ndvi_files():
    files = glob.glob(os.path.join(MODIS_DIR, "MOD13Q1*_NDVI_doy*.tif"))
    result = {}
    for f in files:
        match = re.search(r"doy(\d{7})", os.path.basename(f))
        if match:
            result[match.group(1)] = f
    return result

def doy_to_year_month(doy_str):
    year = int(doy_str[:4])
    day_of_year = int(doy_str[4:7])
    date = datetime(year, 1, 1) + pd.Timedelta(days=day_of_year - 1)
    return date.year, date.month

def main():
    print("=" * 60)
    print("BUILDING FEATURE TABLE FROM REAL SATELLITE DATA")
    print("=" * 60)

    chirps_files = get_chirps_month_files()
    modis_files = get_modis_ndvi_files()

    print(f"\nFound {len(chirps_files)} CHIRPS monthly files")
    print(f"Found {len(modis_files)} MODIS NDVI files")

    modis_by_month = {}
    for doy_str, path in modis_files.items():
        year, month = doy_to_year_month(doy_str)
        modis_by_month.setdefault((year, month), []).append(path)

    rows = []

    for (year, month), chirps_path in sorted(chirps_files.items()):
        ndvi_paths = modis_by_month.get((year, month), [])

        for county in COUNTIES:
            lat, lon = county["lat"], county["lon"]

            rainfall = sample_raster_at_point(chirps_path, lat, lon)

            ndvi_values = [sample_raster_at_point(p, lat, lon) for p in ndvi_paths]
            ndvi_values = [v for v in ndvi_values if not np.isnan(v)]
            ndvi = np.mean(ndvi_values) if ndvi_values else np.nan
            if not np.isnan(ndvi):
                ndvi = ndvi / 10000.0

            elevation = sample_raster_at_point(SRTM_PATH, lat, lon)

            rows.append({
                "year": year,
                "month": month,
                "county": county["name"],
                "state": county["state"],
                "lat": lat,
                "lon": lon,
                "rainfall_mm": rainfall,
                "ndvi": ndvi,
                "elevation_m": elevation,
                "wet_season": 1 if 5 <= month <= 10 else 0
            })

        print(f"Processed {year}-{month:02d}")

    df = pd.DataFrame(rows)

    df["monthly_avg_rainfall"] = df.groupby(["county", "month"])["rainfall_mm"].transform("mean")
    df["rainfall_anomaly"] = (df["rainfall_mm"] - df["monthly_avg_rainfall"]) / df["monthly_avg_rainfall"]

    os.makedirs("data/processed", exist_ok=True)
    df.to_csv(OUTPUT_PATH, index=False)

    print("\n" + "=" * 60)
    print(f"DONE. {len(df)} rows written to {OUTPUT_PATH}")
    print("=" * 60)
    print("\nMissing values per column:")
    print(df.isna().sum())
    print("\nSample rows:")
    print(df.head(10).to_string())

if __name__ == "__main__":
    main()
