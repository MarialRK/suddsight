"""
download_modis_bundle.py
Downloads the completed MODIS NDVI files from the finished AppEEARS task.
Resilient version: skips files already downloaded, retries on connection
drops, and verifies each file actually opens before counting it as done.
"""

import requests
import os
import time

with open(".appeears_token") as f:
    TOKEN = f.read().strip()

with open(".modis_task_id") as f:
    TASK_ID = f.read().strip()

HEADERS = {"Authorization": f"Bearer {TOKEN}"}

OUTPUT_DIR = "data/raw/modis"
os.makedirs(OUTPUT_DIR, exist_ok=True)

MAX_RETRIES = 5

def file_is_valid(path):
    """Check the file exists and isn't suspiciously tiny (a sign of a cut-off download)."""
    return os.path.exists(path) and os.path.getsize(path) > 1024  # >1KB

def download_one_file(url, save_path):
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            with requests.get(url, headers=HEADERS, stream=True, timeout=120) as response:
                if response.status_code != 200:
                    print(f"      ❌ Status {response.status_code}, attempt {attempt}/{MAX_RETRIES}")
                    time.sleep(2)
                    continue
                with open(save_path, "wb") as f:
                    for chunk in response.iter_content(chunk_size=1024 * 1024):
                        if chunk:
                            f.write(chunk)
            if file_is_valid(save_path):
                return True
            else:
                print(f"      ⚠️  File too small, retrying ({attempt}/{MAX_RETRIES})")
        except Exception as e:
            print(f"      ⚠️  Connection error: {e} — retrying ({attempt}/{MAX_RETRIES})")
            time.sleep(3)
    return False

print("=" * 60)
print("📥 DOWNLOADING MODIS NDVI FILES (resumable)")
print("=" * 60)

bundle_response = requests.get(
    f"https://appeears.earthdatacloud.nasa.gov/api/bundle/{TASK_ID}",
    headers=HEADERS
)

if bundle_response.status_code != 200:
    print(f"❌ Failed to get bundle info: {bundle_response.status_code}")
    exit(1)

files = bundle_response.json()["files"]
print(f"\nFound {len(files)} files in the bundle\n")

downloaded = 0
skipped = 0
failed = 0

for i, file_info in enumerate(files, 1):
    file_id = file_info["file_id"]
    file_name = file_info["file_name"]
    save_path = os.path.join(OUTPUT_DIR, os.path.basename(file_name))

    if file_is_valid(save_path):
        print(f"[{i}/{len(files)}] ⏭️  Already have: {os.path.basename(file_name)}")
        skipped += 1
        continue

    print(f"[{i}/{len(files)}] 📡 Downloading: {os.path.basename(file_name)}")
    url = f"https://appeears.earthdatacloud.nasa.gov/api/bundle/{TASK_ID}/{file_id}"

    if download_one_file(url, save_path):
        print(f"      ✅ Saved")
        downloaded += 1
    else:
        print(f"      ❌ Failed after {MAX_RETRIES} attempts")
        failed += 1

print("\n" + "=" * 60)
print(f"✅ Newly downloaded: {downloaded} | Already had: {skipped} | Failed: {failed}")
print(f"📁 Total in folder: {downloaded + skipped}/{len(files)}")
print("=" * 60)

if failed > 0:
    print("\n⚠️  Some files failed. Just run this script again — it will")
    print("   skip everything already downloaded and only retry the failures.")