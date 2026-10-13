import asyncio
import re
import subprocess
import sys
from pathlib import Path
import numpy as np
import rasterio

from backend.geospatial.satellite_catalog import search_sentinel2
from backend.cdse_download import download_product_bands


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def safe_location_name(name: str) -> str:
    """Create a safe folder name for the requested location."""

    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", name.strip())
    cleaned = cleaned.strip("_")

    if not cleaned:
        raise ValueError("Please provide a valid location name.")

    return cleaned[:80]


async def analyse_location(
    location: str,
    latitude: float,
    longitude: float,
    radius_km: float = 2.0,
    max_cloud_cover: float = 20.0,
):
    """
    Download and analyse Sentinel-2 imagery for a location.

    Returns paths to the generated maps and analysis outputs.
    """

    location = safe_location_name(location)

    # 1. Search for satellite imagery.
    catalogue = await search_sentinel2(
        latitude=latitude,
        longitude=longitude,
        radius_km=radius_km,
        max_cloud_cover=max_cloud_cover,
        limit=5,
    )

    products = catalogue.get("results", [])

    if not products:
        raise ValueError(
            "No suitable Sentinel-2 imagery was found. "
            "Try a different date range or cloud-cover limit."
        )

    # 2. Select the most recent matching product.
    selected_product = products[0]
    product_id = selected_product.get("product_id")

    if not product_id:
        raise ValueError(
            "The satellite catalogue did not return a product ID."
        )

    # 3. Download the four required satellite bands.
    product_dir = await download_product_bands(
        product_id=product_id,
        location=location,
        bands=("B02", "B03", "B04", "B08"),
    )

    # 4. Crop the image around the requested coordinates.
    # Use the existing cropping module as a subprocess so its
    # command-line interface and output messages remain available.
    crop_command = [
        sys.executable,
        "-m",
        "backend.geospatial.crop_location_bands",
        "--location",
        location,
        "--latitude",
        str(latitude),
        "--longitude",
        str(longitude),
        "--radius-km",
        str(radius_km),
    ]

    crop_result = await asyncio.to_thread(
        subprocess.run,
        crop_command,
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )

    # Find the cropped image generated for this product.
    processed_dir = (
        PROJECT_ROOT
        / "data"
        / "satellite"
        / "processed"
        / "locations"
        / location
        / product_dir.name
    )

    image_path = processed_dir / f"{location.lower()}_4band_10m.tif"

    if not image_path.exists():
        raise FileNotFoundError(
            f"Cropped image was not created: {image_path}"
        )

    # 5. Calculate NDVI.
    ndvi_result = await asyncio.to_thread(
        subprocess.run,
        [
            sys.executable,
            "-m",
            "backend.geospatial.calculate_location_ndvi",
            "--input",
            str(image_path),
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )

    # 6. Predict land cover.
    prediction_result = await asyncio.to_thread(
        subprocess.run,
        [
            sys.executable,
            "-m",
            "backend.ml.predict_landcover",
            "--input",
            str(image_path),
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )

       # 7. Read NDVI and land-cover rasters to calculate statistics.
    ndvi_path = processed_dir / f"{location.lower()}_ndvi.tif"
    landcover_path = processed_dir / "landcover_prediction.tif"

    if not ndvi_path.exists():
        raise FileNotFoundError(
            f"NDVI raster was not created: {ndvi_path}"
        )

    if not landcover_path.exists():
        raise FileNotFoundError(
            f"Land-cover raster was not created: {landcover_path}"
        )

    with rasterio.open(ndvi_path) as src:
        ndvi_values = src.read(1).astype(np.float32)
        ndvi_nodata = src.nodata

    valid_ndvi = np.isfinite(ndvi_values)

    if ndvi_nodata is not None:
        valid_ndvi &= ndvi_values != ndvi_nodata

    ndvi_values = ndvi_values[valid_ndvi]

    if ndvi_values.size == 0:
        raise ValueError("No valid NDVI pixels were found.")

    ndvi_stats = {
        "mean": round(float(ndvi_values.mean()), 4),
        "minimum": round(float(ndvi_values.min()), 4),
        "maximum": round(float(ndvi_values.max()), 4),
        "pixels_above_0_30_percentage": round(
            float(np.mean(ndvi_values >= 0.30) * 100),
            2,
        ),
    }

    class_definitions = {
        1: ("vegetation", "Vegetation"),
        2: ("built_up", "Built-up"),
        3: ("water", "Water"),
        4: ("bare_land", "Bare land"),
    }

    with rasterio.open(landcover_path) as src:
        prediction = src.read(1)

    valid_prediction = np.isin(
        prediction,
        list(class_definitions.keys()),
    )

    total_valid_pixels = int(valid_prediction.sum())

    if total_valid_pixels == 0:
        raise ValueError("No valid land-cover predictions were found.")

    land_cover = {}

    for class_id, (key, label) in class_definitions.items():
        pixel_count = int(np.count_nonzero(prediction == class_id))

        land_cover[key] = {
            "label": label,
            "pixels": pixel_count,
            "percentage": round(
                pixel_count / total_valid_pixels * 100,
                2,
            ),
        }

    # 8. Return the metadata, statistics, and output paths.
    return {
        "study_area": location,
        "coordinates": {
            "latitude": latitude,
            "longitude": longitude,
        },
        "radius_km": radius_km,
        "satellite_product": product_id,
        "acquisition_datetime": selected_product.get(
            "acquisition_datetime"
        ),
        "cloud_cover_percent": selected_product.get(
            "cloud_cover_percent"
        ),
        "status": "preliminary",
        "independently_validated": False,
        "ndvi": ndvi_stats,
        "total_valid_pixels": total_valid_pixels,
        "land_cover": land_cover,
        "outputs": {
            "processed_image": str(image_path),
            "ndvi_map": str(
                processed_dir / f"{location.lower()}_ndvi.png"
            ),
            "ndvi_raster": str(ndvi_path),
            "landcover_map": str(
                processed_dir / "landcover_prediction.png"
            ),
            "landcover_raster": str(landcover_path),
        },
        "processing_logs": {
            "cropping": crop_result.stdout,
            "ndvi": ndvi_result.stdout,
            "landcover": prediction_result.stdout,
        },
    }