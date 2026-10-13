from pathlib import Path

import numpy as np
import rasterio


# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]

NDVI_FILE = (
    PROJECT_ROOT
    / "data"
    / "satellite"
    / "processed"
    / "yelahanka_ndvi_10m.tif"
)

VEGETATION_THRESHOLD = 0.30


def estimate_vegetation():
    """Estimate vegetation coverage using an NDVI threshold."""

    if not NDVI_FILE.exists():
        raise FileNotFoundError(f"NDVI raster not found: {NDVI_FILE}")

    with rasterio.open(NDVI_FILE) as src:
        ndvi = src.read(1, masked=True)
        valid_mask = (
            ~np.ma.getmaskarray(ndvi)
            & np.isfinite(ndvi.data)
            & (ndvi.data != src.nodata if src.nodata is not None else True)
        )

        valid_values = ndvi.data[valid_mask]

        if valid_values.size == 0:
            raise ValueError("No valid NDVI pixels found.")

        # Estimate vegetation using the selected NDVI threshold.
        vegetation_mask = valid_mask & (ndvi.data >= VEGETATION_THRESHOLD)

        valid_pixels = int(np.count_nonzero(valid_mask))
        vegetation_pixels = int(np.count_nonzero(vegetation_mask))

        vegetation_percentage = (
            vegetation_pixels / valid_pixels
        ) * 100

        # Calculate pixel area in square kilometres.
        pixel_width = abs(src.transform.a)
        pixel_height = abs(src.transform.e)
        pixel_area_km2 = (pixel_width * pixel_height) / 1_000_000

        valid_area_km2 = valid_pixels * pixel_area_km2
        vegetation_area_km2 = vegetation_pixels * pixel_area_km2

    print("\n--- UrbanGreen AI: Vegetation Coverage ---")
    print(f"Study area: Yelahanka, Bengaluru")
    print(f"NDVI threshold: {VEGETATION_THRESHOLD:.2f}")
    print(f"Valid pixels: {valid_pixels:,}")
    print(f"Pixels classified as vegetation: {vegetation_pixels:,}")
    print(f"Estimated vegetation percentage: {vegetation_percentage:.2f}%")
    print(f"Valid pixel area: {valid_area_km2:.2f} km²")
    print(f"Estimated vegetation area: {vegetation_area_km2:.2f} km²")

    print("\nNote: This is a preliminary NDVI-based estimate,")
    print("not a validated land-cover classification.")


if __name__ == "__main__":
    estimate_vegetation()