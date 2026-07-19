"""
download_modis.py
Downloads MODIS NDVI (vegetation index) data covering the Sudd Wetland region.
Source: NASA EarthData / AppEEARS API
Uses username/password login (AppEEARS requires its own session token,
separate from the Earthdata Login profile token).
"""

import os
import requests
import getpass

LOGIN_URL = "https://appeears.earthdatacloud.nasa.gov/api/login"

print("=" * 60)
print("🔑 NASA EARTHDATA LOGIN (for AppEEARS)")
print("=" * 60)
print("Enter the SAME username/password you used to register at")
print("https://urs.earthdata.nasa.gov/")
print()

username = input("Earthdata username: ")
password = getpass.getpass("Earthdata password (hidden): ")

response = requests.post(LOGIN_URL, auth=(username, password))

print(f"\nStatus code: {response.status_code}")

if response.status_code == 200:
    token = response.json()["token"]
    print("✅ Login successful — AppEEARS token acquired.")
    # Save token to a local file (gitignored) so we don't need to log in every time today
    with open(".appeears_token", "w") as f:
        f.write(token)
    print("✅ Token saved to .appeears_token (not committed to git)")
else:
    print("❌ Login failed. Response:")
    print(response.text[:500])