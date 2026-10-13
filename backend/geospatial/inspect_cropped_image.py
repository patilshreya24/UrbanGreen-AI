from pathlib import Path
import rasterio

PROJECT_ROOT = Path(__file__).resolve().parents[2]

image_path = (
    PROJECT_ROOT
    / "data"
    / "satellite"
    / "processed"
    / "locations"
    / "Mysuru_Karnataka"
    / "d72f7b21-be44-474f-a696-7d61fa5666e4"
    / "mysuru_karnataka_4band_10m.tif"
)

with rasterio.open(image_path) as src:
    print("Image verification")
    print("------------------")
    print(f"Dimensions: {src.width} x {src.height}")
    print(f"Number of bands: {src.count}")
    print(f"CRS: {src.crs}")
    print(f"Resolution: {src.res}")
    print(f"Data types: {src.dtypes}")

    assert src.count == 4, "Expected exactly four bands."
    assert src.width > 0 and src.height > 0

    print("\nSUCCESS: Cropped image is valid.")
    