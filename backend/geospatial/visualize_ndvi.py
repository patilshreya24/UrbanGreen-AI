from pathlib import Path

import numpy as np
import rasterio
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap


# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "satellite"
    / "processed"
    / "yelahanka_ndvi_10m.tif"
)

OUTPUT_DIR = PROJECT_ROOT / "data" / "satellite" / "processed"

OUTPUT_PNG = OUTPUT_DIR / "yelahanka_ndvi_map.png"


def visualize_ndvi():
    """Create a colour-coded visualization of the NDVI raster."""

    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"NDVI raster not found: {INPUT_FILE}")

    with rasterio.open(INPUT_FILE) as src:
        ndvi = src.read(1, masked=True)

        # Exclude invalid and NoData pixels.
        values = ndvi.compressed()
        values = values[np.isfinite(values)]

        if values.size == 0:
            raise ValueError("The NDVI raster contains no valid pixels.")

        # A colour scale from low vegetation to high vegetation.
        colors = [
            "#8c510a",  # Brown: low NDVI
            "#dfc27d",  # Tan
            "#f6e8c3",  # Pale yellow
            "#a6d96a",  # Light green
            "#1a9850",  # Green
            "#006837",  # Dark green: higher NDVI
        ]

        cmap = LinearSegmentedColormap.from_list(
            "vegetation_ndvi",
            colors,
            N=256,
        )
        cmap.set_bad("#d9d9d9")

        # Draw the map.
        fig, ax = plt.subplots(figsize=(10, 8))

        image = ax.imshow(
            ndvi,
            cmap=cmap,
            vmin=-1,
            vmax=1,
        )

        ax.set_title(
            "UrbanGreen AI — Yelahanka Vegetation Index",
            fontsize=14,
            pad=14,
        )
        ax.set_xlabel("Pixel column")
        ax.set_ylabel("Pixel row")

        colorbar = fig.colorbar(image, ax=ax, shrink=0.8)
        colorbar.set_label("NDVI")

        fig.text(
            0.5,
            0.02,
            f"Mean NDVI: {values.mean():.4f} | "
            f"Valid pixels: {values.size:,} | "
            "Sentinel-2, 12 May 2026",
            ha="center",
            fontsize=9,
        )

        fig.tight_layout(rect=[0, 0.05, 1, 1])

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        fig.savefig(
            OUTPUT_PNG,
            dpi=200,
            bbox_inches="tight",
        )

        plt.close(fig)

    print("\nNDVI visualization created successfully!")
    print(f"Map saved to: {OUTPUT_PNG}")
    print(f"Mean NDVI: {values.mean():.4f}")
    print(f"Valid pixels: {values.size:,}")


if __name__ == "__main__":
    visualize_ndvi()