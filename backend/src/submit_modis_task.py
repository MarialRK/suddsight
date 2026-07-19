"""
submit_modis_task.py
Submits an AppEEARS task requesting MODIS NDVI data for the Sudd Wetland
bounding box over 2023-2024, matching our CHIRPS date range.
"""

import requests
import json
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__)))
from config import BBOX

with open(".appeears_token") as f:
    TOKEN = f.read().strip()

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}

# Build a GeoJSON polygon from our bounding box
geo_json = {
    "type": "FeatureCollection",
    "features": [{
        "type": "Feature",
        "properties": {},
        "geometry": {
            "type": "Polygon",
            "coordinates": [[
                [BBOX["west"], BBOX["south"]],
                [BBOX["east"], BBOX["south"]],
                [BBOX["east"], BBOX["north"]],
                [BBOX["west"], BBOX["north"]],
                [BBOX["west"], BBOX["south"]]
            ]]
        }
    }]
}

task = {
    "task_type": "area",
    "task_name": "sudd_modis_ndvi_2023_2024",
    "params": {
        "dates": [{"startDate": "01-01-2023", "endDate": "12-31-2024"}],
        "layers": [{"product": "MOD13Q1.061", "layer": "_250m_16_days_NDVI"}],
        "geo": geo_json,
        "output": {"format": {"type": "geotiff"}, "projection": "geographic"}
    }
}

print("=" * 60)
print("📤 SUBMITTING MODIS NDVI TASK TO APPEEARS")
print("=" * 60)

response = requests.post(
    "https://appeears.earthdatacloud.nasa.gov/api/task",
    headers=HEADERS,
    data=json.dumps(task)
)

print(f"Status code: {response.status_code}")

if response.status_code in (200, 201, 202):
    result = response.json()
    task_id = result["task_id"]
    print(f"✅ Task submitted successfully!")
    print(f"📋 Task ID: {task_id}")
    with open(".modis_task_id", "w") as f:
        f.write(task_id)
    print("✅ Task ID saved to .modis_task_id")
    print("\n⏳ NASA will now process this in the background.")
    print("   This can take anywhere from a few minutes to ~1 hour.")
else:
    print("❌ Task submission failed:")
    print(response.text[:1000])