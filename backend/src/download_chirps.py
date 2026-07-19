"""
download_chirps.py
Downloads CHIRPS v3.0 monthly rainfall data (GeoTIFF) covering the Sudd Wetland region.
Source: Climate Hazards Center, UC Santa Barbara (public, no login required)
"""

import requests
import os

# Where to save the files
OUTPUT_DIR = "data/raw/chirps"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# CHIRPS v3.0 monthly global rainfall files are hosted here (updated path, no .gz):
BASE_URL = "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/tifs"

# Start small: pull 2 years first to prove the pipeline works end-to-end.
YEARS = range(2023, 2025)   # 2023, 2024
MONTHS = range(1, 13)       # Jan - Dec

def download_file(url, save_path):
    if os.path.exists(save_path):
        print(f"   Already exists, skipping: {save_path}")
        return True
    try:
        response = requests.get(url, stream=True, timeout=60)
        if response.status_code == 200:
            with open(save_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            return True
        else:
            print(f"   ❌ Failed ({response.status_code}): {url}")
            return False
    except Exception as e:
        print(f"   ❌ Error downloading {url}: {e}")
        return False

def main():
    print("=" * 60)
    print("📥 DOWNLOADING CHIRPS v3.0 MONTHLY RAINFALL DATA")
    print("=" * 60)

    total = len(list(YEARS)) * len(list(MONTHS))
    success_count = 0

    for year in YEARS:
        for month in MONTHS:
            month_str = f"{month:02d}"
            filename = f"chirps-v3.0.{year}.{month_str}.tif"
            url = f"{BASE_URL}/{filename}"
            save_path = os.path.join(OUTPUT_DIR, filename)

            print(f"\n📡 {year}-{month_str}: {url}")
            if download_file(url, save_path):
                success_count += 1

    print("\n" + "=" * 60)
    print(f"✅ DONE: {success_count}/{total} files downloaded successfully")
    print(f"📁 Saved to: {OUTPUT_DIR}")
    print("=" * 60)

if __name__ == "__main__":
    main()