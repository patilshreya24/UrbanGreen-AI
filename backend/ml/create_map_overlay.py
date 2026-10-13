from pathlib import Path

import numpy as np
import rasterio
from PIL import Image


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data" / "satellite" / "processed"

PREDICTION_FILE = (
    DATA_DIR / "yelahanka_landcover_prediction_4band.tif"
)

OUTPUT_DIR = (
    PROJECT_ROOT / "frontend" / "public" / "maps"
)

OUTPUT_FILE = OUTPUT_DIR / "yelahanka-overlay.png"


# Transparent background for ignored pixels.
# Colours match the land-cover classes in the prediction map.
CLASS_COLORS = {
    0: (189, 189, 189),  # Ignored
    1: (35, 155, 86),    # Vegetation
    2: (215, 48, 39),    # Built-up
    3: (44, 127, 184),   # Water
    4: (216, 179, 101),  # Bare land
}


def main():
    if not PREDICTION_FILE.exists():
        raise FileNotFoundError(
            f"Prediction raster not found: {PREDICTION_FILE}"
        )

    with rasterio.open(PREDICTION_FILE) as src:
        prediction = src.read(1)

    height, width = prediction.shape

    # RGBA image: red, green, blue, transparency.
    overlay = np.zeros((height, width, 4), dtype=np.uint8)

    for class_id, color in CLASS_COLORS.items():
        mask = prediction == class_id

        overlay[mask, :3] = color

        # Keep ignored pixels transparent.
        overlay[mask, 3] = 0 if class_id == 0 else 210

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    Image.fromarray(overlay, mode="RGBA").save(OUTPUT_FILE)

    print("Clean map overlay created successfully!")
    print(f"Dimensions: {width} x {height}")
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()