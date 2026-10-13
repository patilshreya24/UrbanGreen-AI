from pathlib import Path

import numpy as np
import rasterio


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data" / "satellite" / "processed"
OUTPUT_DIR = PROJECT_ROOT / "data" / "training"

BLUE_FILE = DATA_DIR / "yelahanka_b02_10m.tif"
GREEN_FILE = DATA_DIR / "yelahanka_b03_10m.tif"
RED_FILE = DATA_DIR / "yelahanka_b04_10m.tif"
NIR_FILE = DATA_DIR / "yelahanka_b08_10m.tif"
LABEL_FILE = DATA_DIR / "yelahanka_labels_10m.tif"

PATCH_SIZE = 128
STRIDE = 64

CLASS_NAMES = {
    0: "Ignored",
    1: "Vegetation",
    2: "Built-up",
    3: "Water",
    4: "Bare land",
}


# ============================================================
# 2. LOAD RASTERS
# ============================================================

def load_raster(path):
    with rasterio.open(path) as src:
        data = src.read(1)
        profile = src.profile.copy()

    return data, profile


# ============================================================
# 3. PREPARE FOUR-BAND TRAINING PATCHES
# ============================================================

def main():

    required_files = (
        BLUE_FILE,
        GREEN_FILE,
        RED_FILE,
        NIR_FILE,
        LABEL_FILE,
    )

    for path in required_files:
        if not path.exists():
            raise FileNotFoundError(
                f"Required file not found: {path}"
            )

    blue, blue_profile = load_raster(BLUE_FILE)
    green, green_profile = load_raster(GREEN_FILE)
    red, red_profile = load_raster(RED_FILE)
    nir, nir_profile = load_raster(NIR_FILE)
    labels, label_profile = load_raster(LABEL_FILE)

    # Check that every raster uses the same grid.
    reference = blue_profile

    for name, profile in (
        ("Green", green_profile),
        ("Red", red_profile),
        ("NIR", nir_profile),
        ("Labels", label_profile),
    ):
        if (
            profile["height"] != reference["height"]
            or profile["width"] != reference["width"]
            or profile["transform"] != reference["transform"]
            or profile["crs"] != reference["crs"]
        ):
            raise ValueError(
                f"{name} raster does not match the blue-band grid."
            )

    if not (
        blue.shape
        == green.shape
        == red.shape
        == nir.shape
        == labels.shape
    ):
        raise ValueError(
            "Image bands and labels have different dimensions."
        )

    # Convert reflectance values to floating point.
    blue = blue.astype(np.float32) / 10000.0
    green = green.astype(np.float32) / 10000.0
    red = red.astype(np.float32) / 10000.0
    nir = nir.astype(np.float32) / 10000.0

    # Channel order: Blue, Green, Red, Near-infrared.
    images = np.stack(
        [blue, green, red, nir],
        axis=-1,
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    image_patches = []
    label_patches = []
    patch_origins = []

    height, width = labels.shape

    patch_class_presence = {
        class_id: 0 for class_id in CLASS_NAMES
    }

    print("\nScanning study area for four-band patches...")

    for row in range(
        0,
        height - PATCH_SIZE + 1,
        STRIDE,
    ):
        for col in range(
            0,
            width - PATCH_SIZE + 1,
            STRIDE,
        ):

            image_patch = images[
                row:row + PATCH_SIZE,
                col:col + PATCH_SIZE,
                :
            ]

            label_patch = labels[
                row:row + PATCH_SIZE,
                col:col + PATCH_SIZE
            ]

            # Keep patches with at least 75% labelled pixels.
            labelled_fraction = np.mean(
                label_patch != 0
            )

            if labelled_fraction < 0.75:
                continue

            image_patches.append(image_patch)
            label_patches.append(label_patch)
            patch_origins.append([row, col])

            for class_id in CLASS_NAMES:
                if np.any(label_patch == class_id):
                    patch_class_presence[class_id] += 1

    if not image_patches:
        raise ValueError(
            "No valid patches found. Check the rasters."
        )

    images_array = np.stack(
        image_patches
    ).astype(np.float32)

    labels_array = np.stack(
        label_patches
    ).astype(np.uint8)

    origins_array = np.asarray(
        patch_origins,
        dtype=np.int32,
    )

    # Save the four-band dataset separately from any older dataset.
    dataset_path = (
        OUTPUT_DIR / "yelahanka_training_patches_4band.npz"
    )

    np.savez_compressed(
        dataset_path,
        images=images_array,
        labels=labels_array,
        origins=origins_array,
    )

    # ========================================================
    # 4. REPORT DATASET INFORMATION
    # ========================================================

    print("\nFour-band dataset preparation completed!")
    print(f"Dataset file: {dataset_path}")
    print(f"Number of patches: {len(images_array)}")
    print(f"Patch dimensions: {PATCH_SIZE} x {PATCH_SIZE}")
    print(f"Input channels: {images_array.shape[-1]}")
    print(f"Image array shape: {images_array.shape}")
    print(f"Label array shape: {labels_array.shape}")

    print("\nCHANNEL ORDER")
    print("0: Blue (B02)")
    print("1: Green (B03)")
    print("2: Red (B04)")
    print("3: Near-infrared (B08)")

    values, counts = np.unique(
        labels_array,
        return_counts=True,
    )

    pixel_counts = {
        int(value): int(count)
        for value, count in zip(values, counts)
    }

    total_pixels = labels_array.size

    print("\nPIXEL DISTRIBUTION")
    print("-" * 55)

    for class_id, class_name in CLASS_NAMES.items():
        count = pixel_counts.get(class_id, 0)
        percentage = 100.0 * count / total_pixels

        print(
            f"{class_name:12s}: "
            f"{count:8,} pixels ({percentage:6.2f}%)"
        )

    print("\nPATCH DISTRIBUTION")
    print("-" * 55)

    for class_id, class_name in CLASS_NAMES.items():
        count = patch_class_presence[class_id]
        percentage = 100.0 * count / len(images_array)

        print(
            f"{class_name:12s}: "
            f"{count:2d}/{len(images_array)} patches "
            f"({percentage:5.1f}%)"
        )

    print(
        "\nThese are training patches, "
        "not an independent evaluation dataset."
    )


if __name__ == "__main__":
    main()