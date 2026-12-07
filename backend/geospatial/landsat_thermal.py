import planetary_computer
from pystac_client import Client
import os
import numpy as np
import rasterio
from rasterio.mask import mask
from rasterio.plot import show
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds
import matplotlib.pyplot as plt
from pathlib import Path

# Microsoft Planetary Computer STAC API
STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"

# Landsat Collection 2 Level-2
COLLECTION = "landsat-c2-l2"


def search_landsat_scenes(
    latitude,
    longitude,
    start_date,
    end_date,
    max_cloud_cover=30
):
    """
    Search Landsat 8/9 satellite scenes for a given location.
    """

    catalog = Client.open(STAC_URL)

    # Create a small bounding box around the location
    radius = 0.05

    bbox = [
        longitude - radius,
        latitude - radius,
        longitude + radius,
        latitude + radius
    ]

    search = catalog.search(
        collections=[COLLECTION],
        bbox=bbox,
        datetime=f"{start_date}/{end_date}",
        max_items=100
    )

    items = list(search.items())

    if not items:
        raise ValueError("No Landsat scenes found for this location and date range.")

    # Filter scenes based on cloud cover
    suitable_items = []

    for item in items:
        cloud_cover = item.properties.get(
            "eo:cloud_cover",
            100
        )

        if cloud_cover <= max_cloud_cover:
            suitable_items.append(item)

    if not suitable_items:
        raise ValueError(
            "No suitable Landsat scenes found within the cloud-cover limit."
        )

    # Select the scene with the lowest cloud cover
    best_item = min(
        suitable_items,
        key=lambda item: item.properties.get("eo:cloud_cover", 100)
    )

    # Sign asset URLs for access
    signed_item = planetary_computer.sign(best_item)

    return {
        "scene_id": signed_item.id,
        "date": str(signed_item.datetime),
        "cloud_cover": signed_item.properties.get("eo:cloud_cover"),
        "available_assets": list(signed_item.assets.keys()),
        "assets": {
            name: asset.href
            for name, asset in signed_item.assets.items()
        }
    }

def process_thermal_band(
    scene_result,
    output_dir,
    latitude,
    longitude,
    radius=0.05
):
    """
    Calculate cloud-masked Land Surface Temperature
    for a selected geographical area.
    """

    import requests
    from rasterio.windows import from_bounds
    from rasterio.warp import transform_bounds

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    assets = scene_result["assets"]

    thermal_path = output_dir / "landsat_thermal.tif"
    qa_path = output_dir / "landsat_qa_pixel.tif"

    def download_asset(url, path):
        response = requests.get(url, timeout=180)
        response.raise_for_status()
        path.write_bytes(response.content)

    print("Downloading thermal band...")
    download_asset(assets["lwir11"], thermal_path)

    print("Downloading quality assessment band...")
    download_asset(assets["qa_pixel"], qa_path)

    with rasterio.open(thermal_path) as thermal_src:

        bounds = [
            longitude - radius,
            latitude - radius,
            longitude + radius,
            latitude + radius
        ]

        projected_bounds = transform_bounds(
            "EPSG:4326",
            thermal_src.crs,
            *bounds
        )

        window = from_bounds(
            *projected_bounds,
            transform=thermal_src.transform
        )

        window = window.round_offsets().round_lengths()

        raw_data = thermal_src.read(
            1,
            window=window
        ).astype(np.float32)

        transform = thermal_src.window_transform(window)

        with rasterio.open(qa_path) as qa_src:
            qa_data = qa_src.read(
                1,
                window=window
            )

        # Exclude fill, dilated cloud, cirrus,
        # cloud, cloud shadow and snow pixels.
        invalid_bits = (
            (1 << 0) |
            (1 << 1) |
            (1 << 2) |
            (1 << 3) |
            (1 << 4) |
            (1 << 5)
        )

        cloud_mask = (qa_data & invalid_bits) != 0

        valid_pixels = (
            (raw_data > 0) &
            (raw_data < 65535) &
            (~cloud_mask)
        )

        # Landsat Collection 2 Level-2 scale and offset
        temperature_kelvin = (
            raw_data * 0.00341802 + 149.0
        )

        temperature_celsius = temperature_kelvin - 273.15

        temperature_celsius[~valid_pixels] = np.nan

        if not np.any(valid_pixels):
            raise ValueError(
                "No valid cloud-free temperature pixels found."
            )

        min_temp = float(np.nanmin(temperature_celsius))
        max_temp = float(np.nanmax(temperature_celsius))
        mean_temp = float(np.nanmean(temperature_celsius))

        # Save clipped temperature raster
        profile = thermal_src.profile.copy()

        profile.update(
            height=temperature_celsius.shape[0],
            width=temperature_celsius.shape[1],
            transform=transform,
            dtype="float32",
            nodata=-9999,
            compress="lzw"
        )

        temperature_path = (
            output_dir / "land_surface_temperature.tif"
        )

        output_data = np.where(
            valid_pixels,
            temperature_celsius,
            -9999
        ).astype(np.float32)

        with rasterio.open(
            temperature_path,
            "w",
            **profile
        ) as dst:
            dst.write(output_data, 1)

    return {
        "minimum_temperature": round(min_temp, 2),
        "maximum_temperature": round(max_temp, 2),
        "average_temperature": round(mean_temp, 2),
        "valid_pixels": int(np.count_nonzero(valid_pixels)),
        "temperature_map": str(temperature_path)
    }

def generate_temperature_map(raster_path, output_path):

    with rasterio.open(raster_path) as src:
        temperature = src.read(1).astype(np.float32)

        if src.nodata is not None:
            temperature[temperature == src.nodata] = np.nan

        fig, ax = plt.subplots(figsize=(10, 8))

        image = ax.imshow(
            temperature,
            cmap="inferno",
            interpolation="nearest"
        )

        colorbar = plt.colorbar(image, ax=ax)
        colorbar.set_label("Land Surface Temperature (°C)")

        ax.set_title("UrbanGreen AI - Land Surface Temperature")
        ax.set_xlabel("Pixel Column")
        ax.set_ylabel("Pixel Row")

        plt.tight_layout()
        plt.savefig(output_path, dpi=200)
        plt.close()

    print("Temperature map saved:", output_path)

def analyse_urban_heat(
    city_name,
    latitude,
    longitude,
    start_date="2025-01-01",
    end_date="2025-03-31",
    max_cloud_cover=30,
    radius=0.05
):
    """
    Analyse land surface temperature for any selected city.
    """

    import re

    # Create a safe folder name for the city
    city_folder = re.sub(
        r"[^a-zA-Z0-9_-]",
        "_",
        city_name.lower()
    )

    output_dir = (
        Path("data")
        / "satellite"
        / "processed"
        / "urban_heat"
        / city_folder
    )

    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"\nStarting urban heat analysis for {city_name}...")

    # Search for Landsat imagery
    scene = search_landsat_scenes(
        latitude=latitude,
        longitude=longitude,
        start_date=start_date,
        end_date=end_date,
        max_cloud_cover=max_cloud_cover
    )

    print("LANDSAT SCENE FOUND:", scene["scene_id"])

    # Calculate land surface temperature
    temperature = process_thermal_band(
        scene_result=scene,
        output_dir=output_dir,
        latitude=latitude,
        longitude=longitude,
        radius=radius
    )

    # Generate temperature map
    map_path = output_dir / "temperature_map.png"

    generate_temperature_map(
        temperature["temperature_map"],
        map_path
    )

    return {
        "city": city_name,
        "scene_id": scene["scene_id"],
        "acquisition_date": scene["date"],
        "cloud_cover": scene["cloud_cover"],
        "minimum_temperature": temperature["minimum_temperature"],
        "maximum_temperature": temperature["maximum_temperature"],
        "average_temperature": temperature["average_temperature"],
        "valid_pixels": temperature["valid_pixels"],
        "temperature_raster": temperature["temperature_map"],
        "temperature_map": str(map_path)
    }

if __name__ == "__main__":

    try:
        result = search_landsat_scenes(
            latitude=12.2958,
            longitude=76.6394,
            start_date="2025-01-01",
            end_date="2025-03-31",
            max_cloud_cover=30
        )

        print("\nLANDSAT SCENE FOUND:", result["scene_id"])

        temperature = process_thermal_band(
            scene_result=result,
            output_dir="data/satellite/processed/urban_heat/mysuru",
            latitude=12.2958,
            longitude=76.6394,
            radius=0.05
        )

        print("\nLAND SURFACE TEMPERATURE RESULTS")
        print("--------------------------------")
        print("Minimum:", temperature["minimum_temperature"], "°C")
        print("Maximum:", temperature["maximum_temperature"], "°C")
        print("Average:", temperature["average_temperature"], "°C")
        print("Valid pixels:", temperature["valid_pixels"])
        print("Raster:", temperature["temperature_map"])
        map_path = "data/satellite/processed/urban_heat/mysuru/temperature_map.png"

        generate_temperature_map(
            temperature["temperature_map"],
            map_path
        )
    except Exception as e:
        print("ERROR:", str(e))