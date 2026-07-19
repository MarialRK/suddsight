"""
download_srtm.py
Downloads SRTM elevation data covering the Sudd Wetland region.
Robust version: verifies file size against server's Content-Length,
retries automatically on incomplete/corrupted downloads, and
validates the file actually opens correctly before declaring success.
"""

import requests
import os
import sys
import time

sys.path.append(os.path.join(os.path.dirname(__file__)))
from config import BBOX

API_KEY = os.environ.get("OPENTOPO_API_KEY")

if not API_KEY:
    print("❌ OPENTOPO_API_KEY environment variable not set.")
    exit(1)

OUTPUT_DIR = "data/raw/srtm"
os.makedirs(OUTPUT_DIR, exist_ok=True)
OUTPUT_PATH = os.path.join(OUTPUT_DIR, "sudd_elevation.tif")

URL = "https://portal.opentopography.org/API/globaldem"
params = {
    "demtype": "SRTMGL1",
    "south": BBOX["south"],
    "north": BBOX["north"],
    "west": BBOX["west"],
    "east": BBOX["east"],
    "outputFormat": "GTiff",
    "API_Key": API_KEY
}

MAX_RETRIES = 5

def attempt_download():
    with requests.get(URL, params=params, stream=True, timeout=180) as response:
        if response.status_code != 200:
            print(f"❌ Server returned status {response.status_code}")
            return False

        expected_size = int(response.headers.get("Content-Length", 0))
        downloaded = 0

        with open(OUTPUT_PATH, "wb") as f:
            for chunk in response.iter_content(chunk_size=1024 * 1024):  # 1MB chunks
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)

        print(f"   Expected: {expected_size} bytes | Got: {downloaded} bytes")

        if expected_size > 0 and downloaded != expected_size:
            print("   ⚠️  Size mismatch — download was incomplete.")
            return False

        return True

def verify_file_opens():
    """Try actually opening the file with rasterio to catch silent corruption."""
    try:
        import rasterio
        with rasterio.open(OUTPUT_PATH) as src:
            _ = src.read(1)  # force a full read
        return True
    except Exception as e:
        print(f"   ⚠️  File failed to open/read: {e}")
        return False

print("=" * 60)
print("📥 DOWNLOADING SRTM ELEVATION DATA (with verification + retry)")
print("=" * 60)

for attempt in range(1, MAX_RETRIES + 1):
    print(f"\n🔄 Attempt {attempt}/{MAX_RETRIES}...")

    if os.path.exists(OUTPUT_PATH):
        os.remove(OUTPUT_PATH)

    success = attempt_download()

    if success:
        print("   ✅ Download size matches expected — verifying file integrity...")
        if verify_file_opens():
            size_mb = os.path.getsize(OUTPUT_PATH) / (1024 * 1024)
            print(f"\n✅ SUCCESS on attempt {attempt}! File verified and readable.")
            print(f"   Saved to: {OUTPUT_PATH} ({size_mb:.2f} MB)")
            break
        else:
            print("   ❌ File downloaded but is corrupted. Retrying...")
    else:
        print("   ❌ Incomplete download. Retrying...")

    if attempt < MAX_RETRIES:
        time.sleep(3)
else:
    print(f"\n❌ FAILED after {MAX_RETRIES} attempts. Your connection may be too unstable for this file size.")
    print("   Consider: trying again later, using mobile data/hotspot, or asking someone with better internet to download it and send it to you.")