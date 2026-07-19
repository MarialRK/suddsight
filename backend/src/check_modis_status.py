"""
check_modis_status.py
Checks the status of the submitted AppEEARS MODIS task.
"""

import requests

with open(".appeears_token") as f:
    TOKEN = f.read().strip()

with open(".modis_task_id") as f:
    TASK_ID = f.read().strip()

HEADERS = {"Authorization": f"Bearer {TOKEN}"}

response = requests.get(
    f"https://appeears.earthdatacloud.nasa.gov/api/status/{TASK_ID}",
    headers=HEADERS
)

print(f"Status code: {response.status_code}")
print(response.json() if response.status_code == 200 else response.text[:500])