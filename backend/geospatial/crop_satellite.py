import json
from pathlib import Path

import rasterio
from rasterio.mask import mask
from rasterio.warp import transform_geom


# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]

AOI_FILE = PROJECT_ROOT / "data" / "aoi" / "yelahanka.geojson"
RAW_DIR = PROJECT_ROOT / "data" / "satellite" / "raw"
OUTPUT_DIR = PROJECT_ROOT / "data" / "satellite" / "processed"


def crop_band(band_name: str, geometry: dict) -> None:
    """Crop one Sentinel-2 band to the selected study area."""

    input_files = list(RAW_DIR.glob(f"*_{band_name}_10m.jp2"))

    if not input_files:
        raise FileNotFoundError(
            f"Could not find the {band_name} band in {RAW_DIR}"
        )

    input_path = input_files[0]
    output_path = OUTPUT_DIR / f"yelahanka_{band_name.lower()}_10m.tif"

    with rasterio.open(input_path) as src:
        # GeoJSON coordinates are longitude/latitude (EPSG:4326).
        # Convert the boundary to the satellite image's CRS.
        projected_geometry = transform_geom(
            "EPSG:4326",
            src.crs,
            geometry,
        )

        # Crop the image to the selected boundary.
        cropped_image, cropped_transform = mask(
            src,
            [projected_geometry],
            crop=True,
            filled=False,
        )

        # Save the cropped image as a GeoTIFF.
        profile = src.profile.copy()
        profile.update(
            driver="GTiff",
            height=cropped_image.shape[1],
            width=cropped_image.shape[2],
            transform=cropped_transform,
            compress="deflate",
        )

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        with rasterio.open(output_path, "w", **profile) as dst:
            dst.write(cropped_image)

    print(f"Saved {band_name} crop: {output_path}")
    print(f"Crop dimensions: {cropped_image.shape[2]} x {cropped_image.shape[1]} pixels")


def main() -> None:
    with open(AOI_FILE, "r", encoding="utf-8") as file:
        aoi = json.load(file)

    if aoi.get("type") != "Polygon":
        raise ValueError("The study area must be a GeoJSON Polygon.")

    geometry = aoi

        # Crop all four Sentinel-2 bands.
    crop_band("B02", geometry)  # Blue
    crop_band("B03", geometry)  # Green
    crop_band("B04", geometry)  # Red
    crop_band("B08", geometry)  # Near-infrared

    print("\nAll four satellite bands cropped successfully!")


if __name__ == "__main__":
    main()