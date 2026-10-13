import argparse
from pathlib import Path

import numpy as np
import rasterio


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def calculate_ndvi(input_image: str, output_dir: str | None = None):
    """
    Calculate NDVI from a four-band Sentinel-2 image.

    Band order:
    1. B02 - Blue
    2. B03 - Green
    3. B04 - Red
    4. B08 - Near Infrared
    """

    input_path = Path(input_image).resolve()

    if not input_path.exists():
        raise FileNotFoundError(
            f"Input satellite image not found: {input_path}"
        )

    output_path = (
        Path(output_dir).resolve()
        if output_dir
        else input_path.parent
    )
    output_path.mkdir(parents=True, exist_ok=True)

    location_name = input_path.stem.replace(
        "_4band_10m", ""
    )

    ndvi_path = output_path / f"{location_name}_ndvi.tif"
    preview_path = output_path / f"{location_name}_ndvi.png"

    with rasterio.open(input_path) as src:
        if src.count < 4:
            raise ValueError(
                "Input image must contain four bands in "
                "B02, B03, B04, B08 order."
            )

        red = src.read(3).astype(np.float32)
        nir = src.read(4).astype(np.float32)

        profile = src.profile.copy()

    denominator = nir + red

    valid = (
        np.isfinite(red)
        & np.isfinite(nir)
        & (denominator != 0)
        & ((red != 0) | (nir != 0))
    )

    ndvi = np.full(red.shape, np.nan, dtype=np.float32)

    ndvi[valid] = (
        (nir[valid] - red[valid])
        / denominator[valid]
    )

    if not np.any(valid):
        raise ValueError("No valid pixels available for NDVI.")

    profile.update(
        driver="GTiff",
        count=1,
        dtype="float32",
        nodata=-9999.0,
        compress="lzw",
    )

    with rasterio.open(ndvi_path, "w", **profile) as dst:
        dst.write(
            np.where(valid, ndvi, -9999.0).astype(np.float32),
            1,
        )

    valid_values = ndvi[valid]
    vegetation = valid & (ndvi >= 0.30)

    vegetation_percentage = (
        vegetation.sum() / valid.sum()
    ) * 100

    print("\nNDVI calculation completed")
    print("---------------------------")
    print(f"Location: {location_name}")
    print(f"Valid pixels: {valid.sum()}")
    print(f"Mean NDVI: {valid_values.mean():.4f}")
    print(f"Minimum NDVI: {valid_values.min():.4f}")
    print(f"Maximum NDVI: {valid_values.max():.4f}")
    print(
        f"Pixels with NDVI >= 0.30: "
        f"{vegetation_percentage:.2f}%"
    )
    print(f"NDVI raster: {ndvi_path}")

    # Generate an NDVI visualization.
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.figure(figsize=(8, 6))
    plt.imshow(
        np.ma.masked_invalid(ndvi),
        vmin=-1,
        vmax=1,
        cmap="RdYlGn",
    )
    plt.colorbar(label="NDVI")
    plt.title(f"{location_name} Vegetation Index (NDVI)")
    plt.axis("off")
    plt.tight_layout()
    plt.savefig(preview_path, dpi=180)
    plt.close()

    print(f"NDVI preview: {preview_path}")

    return {
        "location": location_name,
        "mean_ndvi": round(float(valid_values.mean()), 4),
        "minimum_ndvi": round(float(valid_values.min()), 4),
        "maximum_ndvi": round(float(valid_values.max()), 4),
        "pixels_above_0_30_percentage": round(
            float(vegetation_percentage), 2
        ),
        "valid_pixels": int(valid.sum()),
        "ndvi_raster": str(ndvi_path),
        "ndvi_preview": str(preview_path),
    }


def main():
    parser = argparse.ArgumentParser(
        description="Calculate NDVI for a satellite image."
    )

    parser.add_argument(
        "--input",
        required=True,
        help="Path to the four-band satellite GeoTIFF.",
    )

    parser.add_argument(
        "--output-dir",
        default=None,
        help="Optional directory for NDVI outputs.",
    )

    args = parser.parse_args()

    calculate_ndvi(
        input_image=args.input,
        output_dir=args.output_dir,
    )


if __name__ == "__main__":
    main()