import os
import numpy as np
import rasterio
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from pathlib import Path
from rasterio.warp import reproject, Resampling
from scipy.ndimage import distance_transform_edt


def generate_flood_susceptibility(
    landcover_path,
    dem_path,
    output_dir
):
    """
    Generate a preliminary urban flood-susceptibility map.

    Inputs:
    1. Land-cover prediction raster
    2. Digital Elevation Model (DEM)

    Factors:
    1. Elevation
    2. Slope
    3. Distance from water
    4. Land cover
    """

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # -----------------------------------------
    # 1. LOAD LAND-COVER RASTER
    # -----------------------------------------

    with rasterio.open(landcover_path) as land_src:

        landcover = land_src.read(1)

        profile = land_src.profile.copy()

        transform = land_src.transform
        crs = land_src.crs

        height = land_src.height
        width = land_src.width

        pixel_size = abs(transform.a)

    valid_mask = np.isin(landcover, [1, 2, 4])

    # -----------------------------------------
    # 2. ALIGN DEM WITH LAND-COVER RASTER
    # -----------------------------------------

    elevation = np.full(
        (height, width),
        np.nan,
        dtype=np.float32
    )

    with rasterio.open(dem_path) as dem_src:

        reproject(
            source=rasterio.band(dem_src, 1),
            destination=elevation,
            src_transform=dem_src.transform,
            src_crs=dem_src.crs,
            src_nodata=dem_src.nodata,
            dst_transform=transform,
            dst_crs=crs,
            dst_nodata=np.nan,
            resampling=Resampling.bilinear
        )

    valid_mask &= np.isfinite(elevation)

    if not np.any(valid_mask):
        raise ValueError("No valid overlapping DEM pixels found.")

    # -----------------------------------------
    # 3. CALCULATE SLOPE
    # -----------------------------------------

    safe_elevation = np.where(
        np.isfinite(elevation),
        elevation,
        np.nanmedian(elevation[valid_mask])
    )

    dy, dx = np.gradient(
        safe_elevation,
        pixel_size,
        pixel_size
    )

    slope = np.degrees(
        np.arctan(np.sqrt(dx**2 + dy**2))
    )

    # -----------------------------------------
    # 4. CALCULATE ELEVATION SUSCEPTIBILITY
    # -----------------------------------------

    valid_elevation = elevation[valid_mask]

    elev_p10, elev_p90 = np.percentile(
        valid_elevation,
        [10, 90]
    )

    elevation_score = np.clip(
        (elev_p90 - elevation) /
        max(elev_p90 - elev_p10, 0.001),
        0,
        1
    )

    # -----------------------------------------
    # 5. CALCULATE SLOPE SUSCEPTIBILITY
    # -----------------------------------------

    slope_p10, slope_p90 = np.percentile(
        slope[valid_mask],
        [10, 90]
    )

    slope_score = np.clip(
        (slope_p90 - slope) /
        max(slope_p90 - slope_p10, 0.001),
        0,
        1
    )

    # -----------------------------------------
    # 6. CALCULATE DISTANCE FROM WATER
    # -----------------------------------------

    water_mask = landcover == 3

    if not np.any(water_mask):
        raise ValueError("No water pixels found in land-cover raster.")

    distance = distance_transform_edt(
        ~water_mask,
        sampling=(pixel_size, pixel_size)
    )

    water_score = np.exp(-distance / 500.0)

    # -----------------------------------------
    # 7. ASSIGN LAND-COVER WEIGHTS
    # -----------------------------------------

    landcover_score = np.zeros(
        (height, width),
        dtype=np.float32
    )

    landcover_weights = {
        1: 0.25,  # Vegetation
        2: 0.80,  # Built-up
        3: 1.00,  # Water
        4: 0.60   # Bare land
    }

    for class_id, weight in landcover_weights.items():
        landcover_score[landcover == class_id] = weight

    # -----------------------------------------
    # 8. CALCULATE FINAL SUSCEPTIBILITY SCORE
    # -----------------------------------------

    susceptibility = (
        0.25 * elevation_score +
        0.20 * slope_score +
        0.30 * water_score +
        0.25 * landcover_score
    )

    susceptibility[~valid_mask] = np.nan

    # -----------------------------------------
    # 9. CLASSIFY SUSCEPTIBILITY ZONES
    # -----------------------------------------

    zones = np.zeros(
        (height, width),
        dtype=np.uint8
    )

    zones[valid_mask & (susceptibility < 0.33)] = 1

    zones[
        valid_mask &
        (susceptibility >= 0.33) &
        (susceptibility < 0.66)
    ] = 2

    zones[valid_mask & (susceptibility >= 0.66)] = 3
    # Existing water bodies are represented separately.
    water_mask = (landcover == 3) & np.isfinite(elevation)
    zones[water_mask] = 4
    
    # -----------------------------------------
    # 10. SAVE SUSCEPTIBILITY RASTER
    # -----------------------------------------

    profile.update(
        dtype="float32",
        count=1,
        nodata=-9999,
        compress="deflate"
    )

    with rasterio.open(
        output_dir / "flood_susceptibility.tif",
        "w",
        **profile
    ) as dst:

        dst.write(
            np.where(
                valid_mask,
                susceptibility,
                -9999
            ).astype(np.float32),
            1
        )

    # -----------------------------------------
    # 11. SAVE FLOOD ZONE RASTER
    # -----------------------------------------

    zone_profile = profile.copy()
    zone_profile.update(
        dtype="uint8",
        nodata=0
    )

    with rasterio.open(
        output_dir / "flood_zones.tif",
        "w",
        **zone_profile
    ) as dst:

        dst.write(zones, 1)

    # -----------------------------------------
    # 12. GENERATE SUSCEPTIBILITY MAP
    # -----------------------------------------
    print("\n--- FLOOD MAP DEBUG ---")
    print("Susceptibility shape:", susceptibility.shape)
    print("Valid susceptibility pixels:", np.isfinite(susceptibility).sum())
    print("Minimum:", np.nanmin(susceptibility))
    print("Maximum:", np.nanmax(susceptibility))
    print("Mean:", np.nanmean(susceptibility))
    print("Water pixels:", water_mask.sum())
    print("Valid land pixels:", valid_mask.sum())
    print("-----------------------\n")
    from matplotlib.colors import ListedColormap
    from matplotlib.patches import Patch

    fig, ax = plt.subplots(figsize=(10, 8), facecolor="white")

    masked_data = np.ma.masked_invalid(susceptibility)

    image = ax.imshow(
     masked_data,
     cmap="RdYlBu_r",
     vmin=0,
     vmax=1,
     interpolation="nearest"
    )

    fig.colorbar(image, ax=ax, label="Flood Susceptibility Score")

# Display existing water bodies in blue
    water_overlay = np.ma.masked_where(
     ~water_mask,
     np.ones_like(landcover, dtype=np.uint8)
    )

    ax.imshow(
     water_overlay,
     cmap=ListedColormap(["#2c7fb8"]),
     vmin=0,
     vmax=1,
     interpolation="nearest"
    )

    ax.legend(
     handles=[
        Patch(facecolor="#2c7fb8", label="Existing Water Bodies")
     ],
     loc="upper right"
    )

    ax.set_title("UrbanGreen AI - Flood Susceptibility Map")
    ax.set_xlabel("Pixel Column")
    ax.set_ylabel("Pixel Row")

    fig.tight_layout()

    fig.savefig(
     output_dir / "flood_susceptibility.png",
     dpi=200,
     facecolor="white",
     bbox_inches="tight"
    )

    plt.close(fig)

    # -----------------------------------------
    # 13. CALCULATE ZONE STATISTICS
    # -----------------------------------------

    total = int(valid_mask.sum())

    statistics = {}

    for zone_id, zone_name in [
        (1, "Low"),
        (2, "Moderate"),
        (3, "High")
    ]:

        count = int(np.sum(zones == zone_id))

        statistics[zone_name] = {
            "pixels": count,
            "percentage": round(
                count / total * 100, 2
            )
        }

    return {
        "total_pixels": total,
        "zones": statistics,
        "average_susceptibility": round(
            float(np.nanmean(susceptibility)),
            3
        ),
        "map_path": str(
            output_dir / "flood_susceptibility.png"
        ),
        "raster_path": str(
            output_dir / "flood_susceptibility.tif"
        )
    }