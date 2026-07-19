"""
clip_chirps.py
Clips downloaded global CHIRPS rainfall GeoTIFFs down to the Sudd Wetland
bounding box, producing much smaller region-specific files.
"""

import rasterio
from rasterio.windows import from_bounds
import os
import glob
import sys

sys.path.append(os.path.join(os.path.dirname(__file__)))
from config import BBOX

INPUT_DIR = "data/raw/chirps"
OUTPUT_DIR = "data/processed/chirps_clipped"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def clip_file(input_path, output_path):
    with rasterio.open(input_path) as src:
        window = from_bounds(
            BBOX["west"], BBOX["south"], BBOX["east"], BBOX["north"],
            transform=src.transform
        )
        data = src.read(1, window=window)
        transform = src.window_transform(window)

        profile = src.profile
        profile.update({
            "height": data.shape[0],
            "width": data.shape[1],
            "transform": transform
        })

        with rasterio.open(output_path, "w", **profile) as dst:
            dst.write(data, 1)

def main():
    print("=" * 60)
    print("✂️  CLIPPING CHIRPS DATA TO SUDD WETLAND BOUNDING BOX")
    print("=" * 60)

    files = sorted(glob.glob(os.path.join(INPUT_DIR, "*.tif")))
    print(f"\nFound {len(files)} files to clip\n")

    for f in files:
        filename = os.path.basename(f)
        output_path = os.path.join(OUTPUT_DIR, filename)
        try:
            clip_file(f, output_path)
            print(f"✅ Clipped: {filename}")
        except Exception as e:
            print(f"❌ Error clipping {filename}: {e}")

    print("\n" + "=" * 60)
    print(f"✅ DONE. Clipped files saved to: {OUTPUT_DIR}")
    print("=" * 60)

if __name__ == "__main__":
    main()