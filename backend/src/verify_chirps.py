"""
verify_chirps.py
Sanity-checks one clipped CHIRPS file: prints its shape and rainfall value range.
"""

import rasterio
import numpy as np

FILE = "data/processed/chirps_clipped/chirps-v3.0.2023.06.tif"  # June 2023, wet season

with rasterio.open(FILE) as src:
    data = src.read(1)
    print(f"Shape (rows, cols): {data.shape}")
    print(f"CRS: {src.crs}")
    print(f"Bounds: {src.bounds}")
    print(f"Min rainfall: {np.nanmin(data):.2f} mm")
    print(f"Max rainfall: {np.nanmax(data):.2f} mm")
    print(f"Mean rainfall: {np.nanmean(data):.2f} mm")