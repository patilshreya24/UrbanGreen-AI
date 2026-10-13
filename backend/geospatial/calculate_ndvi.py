from pathlib import Path

import numpy as np
import rasterio


# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]

PROCESSED_DIR = PROJECT_ROOT / "data" / "satellite" / "processed"

RED_FILE = PROCESSED_DIR / "yelahanka_b04_10m.tif"
NIR_FILE = PROCESSED_DIR / "yelahanka_b08_10m.tif"

OUTPUT_FILE = PROCESSED_DIR / "yelahanka_ndvi_10m.tif"


def calculate_ndvi():
    """Calculate NDVI from Sentinel-2 red and near-infrared bands."""

    # Check that both cropped images exist.
    if not RED_FILE.exists():
        raise FileNotFoundError(f"Red band not found: {RED_FILE}")

    if not NIR_FILE.exists():
        raise FileNotFoundError(f"Near-infrared band not found: {NIR_FILE}")

    # Open both satellite images.
    with rasterio.open(RED_FILE) as red_src, \
            rasterio.open(NIR_FILE) as nir_src:

        # Ensure both bands cover the same pixels.
        if red_src.shape != nir_src.shape:
            raise ValueError("The red and NIR images have different dimensions.")

        if red_src.transform != nir_src.transform:
            raise ValueError("The red and NIR images are not aligned.")

        if red_src.crs != nir_src.crs:
            raise ValueError("The red and NIR images use different coordinate systems.")

        # Read the images as floating-point arrays.
        red = red_src.read(1, masked=True).astype(np.float32)
        nir = nir_src.read(1, masked=True).astype(np.float32)

        # Calculate the denominator.
        denominator = nir + red

        # Exclude masked pixels and pixels where division is undefined.
        invalid = (
            np.ma.getmaskarray(red)
            | np.ma.getmaskarray(nir)
            | (denominator.data == 0)
        )

        # Initialise the output with NoData values.
        ndvi = np.full(red.shape, -9999.0, dtype=np.float32)

        # Calculate NDVI only for valid pixels.
        valid = ~invalid

        ndvi[valid] = (
            (nir.data[valid] - red.data[valid])
            / denominator.data[valid]
        )

        # Save NDVI as a GeoTIFF.
        profile = red_src.profile.copy()

        profile.update(
            driver="GTiff",
            dtype="float32",
            count=1,
            nodata=-9999.0,
            compress="deflate",
        )

        with rasterio.open(OUTPUT_FILE, "w", **profile) as dst:
            dst.write(ndvi, 1)

            dst.set_band_description(
                1,
                "Normalized Difference Vegetation Index"
            )

    # Display a summary of the results.
    valid_values = ndvi[valid]

    if valid_values.size == 0:
        raise ValueError("No valid pixels were available for NDVI calculation.")

    print("\nNDVI calculation completed successfully!")
    print(f"Output file: {OUTPUT_FILE}")
    print(f"Image dimensions: {ndvi.shape[1]} x {ndvi.shape[0]} pixels")
    print(f"Valid pixels: {valid_values.size:,}")
    print(f"Minimum NDVI: {valid_values.min():.4f}")
    print(f"Maximum NDVI: {valid_values.max():.4f}")
    print(f"Mean NDVI: {valid_values.mean():.4f}")


if __name__ == "__main__":
    calculate_ndvi()