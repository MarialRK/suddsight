"""
parse_ocha.py
Parses the three OCHA flood-affected-people reports into a clean,
combined table of flood events matching our 9 target counties.
"""

import pandas as pd
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__)))
from config import COUNTIES

OCHA_DIR = "data/raw/ocha"
OUTPUT_PATH = "data/processed/ocha_flood_events.csv"

TARGET_COUNTIES = [c["name"].lower() for c in COUNTIES]

def normalize_county(name):
    if pd.isna(name):
        return None
    return str(name).strip().lower()

def matches_target(county_name):
    """Fuzzy match: check if any target county name appears in this string."""
    if county_name is None:
        return None
    for target in TARGET_COUNTIES:
        if target in county_name or county_name in target:
            return target
    return None

events = []

# --- File 1: 2024 report (clean, no per-event date -> assign to known flood season) ---
path = os.path.join(OCHA_DIR, "SSD_Flood_Response_20122024.xlsx")
df = pd.read_excel(path, sheet_name="Floods_affected_People")
for _, row in df.iterrows():
    county = matches_target(normalize_county(row.get("Admin2")))
    if county:
        events.append({
            "county_matched": county,
            "state": row.get("Admin1"),
            "year": 2024,
            "month": 10,  # 2024 South Sudan floods peaked Aug-Dec; using Oct as season midpoint
            "affected_people": row.get("People_Affected"),
            "source": "OCHA_2024"
        })

# --- File 2: 2022 report (skip HXL tag row) ---
path = os.path.join(OCHA_DIR, "ssd_flood_response_301122.xlsx")
df = pd.read_excel(path, sheet_name="As of November 2022")
df = df[1:]  # drop the HXL tag row
for _, row in df.iterrows():
    county = matches_target(normalize_county(row.get("County")))
    if county:
        try:
            affected = float(row.get("Assessed number of flood-affected people"))
        except (ValueError, TypeError):
            affected = None
        events.append({
            "county_matched": county,
            "state": row.get("State"),
            "year": 2022,
            "month": 11,
            "affected_people": affected,
            "source": "OCHA_2022"
        })

# --- File 3: 2021 report (has real per-event months) ---
path = os.path.join(OCHA_DIR, "ss_floodsaffected_people_20211213.xlsx")
df = pd.read_excel(path, sheet_name="Sheet1")
for _, row in df.iterrows():
    county = matches_target(normalize_county(row.get("County")))
    if county:
        month_val = row.get("Month Flood Incident")
        if pd.notna(month_val):
            try:
                date = pd.to_datetime(month_val)
                year, month = date.year, date.month
                if year < 2015 or year > 2026:  # sanity check catches bad parses
                    year, month = 2021, 8
            except Exception:
                year, month = 2021, 8
        else:
            year, month = 2021, 8
        events.append({
            "county_matched": county,
            "state": row.get("State"),
            "year": year,
            "month": month,
            "affected_people": row.get("Affected People"),
            "source": "OCHA_2021"
        })

events_df = pd.DataFrame(events)

os.makedirs("data/processed", exist_ok=True)
events_df.to_csv(OUTPUT_PATH, index=False)

print("=" * 60)
print("✅ OCHA FLOOD EVENTS PARSED")
print("=" * 60)
print(f"\nTotal matched events: {len(events_df)}")
print(f"Saved to: {OUTPUT_PATH}\n")
print("Events per county:")
print(events_df["county_matched"].value_counts())
print("\nFull table:")
print(events_df.to_string())