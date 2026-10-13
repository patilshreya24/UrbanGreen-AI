import json
from pathlib import Path

import numpy as np
import rasterio
from rasterio.mask import mask
from rasterio.warp import Resampling, reproject, transform_geom


# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]

AOI_FILE = PROJECT_ROOT / "data" / "aoi" / "yelahanka.geojson"
WORLDCOVER_DIR = PROJECT_ROOT / "data" / "worldcover"
OUTPUT_DIR = PROJECT_ROOT / "data" / "satellite" / "processed"

OUTPUT_FILE = OUTPUT_DIR / "yelahanka_labels_10m.tif"

# Target class IDs
NODATA = 0
VEGETATION = 1
BUILT_UP = 2
WATER = 3
BARE_LAND = 4


def prepare_labels():
    """Crop WorldCover and map its classes into four target categories."""

    worldcover_files = list(WORLDCOVER_DIR.glob("*.tif"))

    if not worldcover_files:
        raise FileNotFoundError(
            f"No WorldCover GeoTIFF found in {WORLDCOVER_DIR}"
        )

    with open(AOI_FILE, "r", encoding="utf-8") as file:
        aoi = json.load(file)

    with rasterio.open(worldcover_files[0]) as src:
        # GeoJSON uses longitude/latitude (EPSG:4326).
        projected_aoi = transform_geom(
            "EPSG:4326",
            src.crs,
            aoi,
        )

        # Crop the reference labels to the selected study area.
        cropped, cropped_transform = mask(
            src,
            [projected_aoi],
            crop=True,
            filled=True,
            nodata=0,
        )

        source_labels = cropped[0]

        # Reclassify WorldCover codes into our target classes.
        labels = np.zeros(source_labels.shape, dtype=np.uint8)

        # Vegetation: trees, shrubs, grass, cropland, wetlands and mangroves.
        for code in (10, 20, 30, 40, 90, 95):
            labels[source_labels == code] = VEGETATION

        # Built-up areas.
        labels[source_labels == 50] = BUILT_UP

        # Permanent water.
        labels[source_labels == 80] = WATER

        # Bare or sparsely vegetated land.
        labels[source_labels == 60] = BARE_LAND

        # Reproject labels to match the cropped B04 satellite band.
        reference_file = OUTPUT_DIR / "yelahanka_b04_10m.tif"

        with rasterio.open(reference_file) as reference:
            aligned_labels = np.zeros(
                (reference.height, reference.width),
                dtype=np.uint8,
            )

            reproject(
                source=labels,
                destination=aligned_labels,
                src_transform=cropped_transform,
                src_crs=src.crs,
                dst_transform=reference.transform,
                dst_crs=reference.crs,
                src_nodata=NODATA,
                dst_nodata=NODATA,
                resampling=Resampling.nearest,
            )

            # Save labels using the satellite band's grid.
            profile = reference.profile.copy()
            profile.update(
                driver="GTiff",
                dtype="uint8",
                count=1,
                nodata=NODATA,
                compress="deflate",
            )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with rasterio.open(OUTPUT_FILE, "w", **profile) as dst:
        dst.write(aligned_labels, 1)

        dst.set_band_description(
            1,
            "Land-cover labels: 0=ignore, 1=vegetation, "
            "2=built-up, 3=water, 4=bare land",
        )

    # Report class counts for quality checking.
    values, counts = np.unique(aligned_labels, return_counts=True)

    print("\nWorldCover label preparation completed!")
    print(f"Output: {OUTPUT_FILE}")
    print(f"Dimensions: {aligned_labels.shape[1]} x {aligned_labels.shape[0]}")

    class_names = {
        0: "Ignored / unclassified",
        1: "Vegetation",
        2: "Built-up",
        3: "Water",
        4: "Bare land",
    }

    for value, count in zip(values, counts):
        print(f"{class_names[int(value)]}: {int(count):,} pixels")

    print("\nLabels are aligned to the cropped B04 raster grid.")


if __name__ == "__main__":
    prepare_labels()