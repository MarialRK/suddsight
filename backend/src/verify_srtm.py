"""
verify_srtm.py
Sanity-checks the SRTM elevation file: prints shape and elevation range.
"""

import rasterio
import numpy as np

FILE = "data/raw/srtm/sudd_elevation.tif"

with rasterio.open(FILE) as src:
    data = src.read(1)
    print(f"Shape (rows, cols): {data.shape}")
    print(f"CRS: {src.crs}")
    print(f"Bounds: {src.bounds}")
    print(f"Min elevation: {np.nanmin(data):.1f} m")
    print(f"Max elevation: {np.nanmax(data):.1f} m")
    print(f"Mean elevation: {np.nanmean(data):.1f} m")