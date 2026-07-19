with open("data/raw/srtm/sudd_elevation.tif", "rb") as f:
    header = f.read(20)
print(header)