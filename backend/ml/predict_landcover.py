from pathlib import Path
import argparse

import numpy as np
import rasterio
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

from backend.ml.train_unet import UNet


PROJECT_ROOT = Path(__file__).resolve().parents[2]

MODEL_FILE = (
    PROJECT_ROOT / "data" / "models" / "unet_yelahanka_4band.pth"
)

DEVICE = torch.device("cpu")
_MODEL_CACHE = None
CLASS_NAMES = {
    0: "Ignored",
    1: "Vegetation",
    2: "Built-up",
    3: "Water",
    4: "Bare land",
}

COLORS = [
    "#bdbdbd",
    "#239b56",
    "#d73027",
    "#2c7fb8",
    "#d8b365",
]

def load_prediction_model():
    global _MODEL_CACHE

    if _MODEL_CACHE is not None:
        return _MODEL_CACHE

    if not MODEL_FILE.exists():
        raise FileNotFoundError(
            f"Model checkpoint not found: {MODEL_FILE}"
        )

    checkpoint = torch.load(
        MODEL_FILE,
        map_location=DEVICE,
        weights_only=True,
    )

    if checkpoint["input_channels"] != 4:
        raise ValueError("Model must accept four input channels.")

    model = UNet(
        in_channels=checkpoint["input_channels"],
        num_classes=checkpoint["num_classes"],
        base=checkpoint["base_channels"],
    ).to(DEVICE)

    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    _MODEL_CACHE = model

    print(f"Loaded model: {MODEL_FILE.name}")

    return _MODEL_CACHE

def main(input_path=None, output_dir=None):
  if input_path is None:
    parser = argparse.ArgumentParser(
        description="Predict land cover from four-band satellite imagery."
    )

    parser.add_argument(
        "--input",
        required=True,
        help="Path to the four-band satellite GeoTIFF."
    )

    parser.add_argument(
        "--output-dir",
        default=None,
        help="Directory for prediction outputs."
    )

    args = parser.parse_args()
  else:
    args = argparse.Namespace(
        input=str(input_path),
        output_dir=output_dir,
    )

    input_path = Path(args.input).resolve()

    if not input_path.exists():
        raise FileNotFoundError(
            f"Satellite image not found: {input_path}"
        )

    if not MODEL_FILE.exists():
        raise FileNotFoundError(
            f"Model checkpoint not found: {MODEL_FILE}"
        )

    output_dir = (
        Path(args.output_dir).resolve()
        if args.output_dir
        else input_path.parent
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    output_raster = output_dir / "landcover_prediction.tif"
    output_map = output_dir / "landcover_prediction.png"

    # --------------------------------------------------
    # 1. LOAD FOUR-BAND IMAGE
    # Band order: B02, B03, B04, B08
    # --------------------------------------------------

    with rasterio.open(input_path) as src:
        if src.count != 4:
            raise ValueError(
                f"Expected four bands, but found {src.count}."
            )

        profile = src.profile.copy()
        image = src.read().astype(np.float32) / 10000.0

        print(f"Input image: {input_path}")
        print(f"Image dimensions: {src.width} x {src.height}")
        print(f"Input bands: {src.count}")
        print(f"Coordinate system: {src.crs}")

    if not np.isfinite(image).all():
        raise ValueError("Input contains invalid or non-finite values.")

    image_tensor = torch.from_numpy(image).unsqueeze(0).to(DEVICE)

    # --------------------------------------------------
    # 2. LOAD TRAINED MODEL
    # --------------------------------------------------

    model = load_prediction_model()

   

    # --------------------------------------------------
    # 3. PREDICT LAND COVER
    # --------------------------------------------------

    with torch.inference_mode():
        logits = model(image_tensor)
        prediction = (
            logits.argmax(dim=1)
            .squeeze(0)
            .cpu()
            .numpy()
            .astype(np.uint8)
        )

    # --------------------------------------------------
    # 4. SAVE PREDICTION RASTER
    # --------------------------------------------------

    profile.update(
        driver="GTiff",
        dtype="uint8",
        count=1,
        nodata=0,
        compress="deflate",
    )

    with rasterio.open(output_raster, "w", **profile) as dst:
        dst.write(prediction, 1)
        dst.set_band_description(
            1, "Four-band U-Net predicted land-cover class"
        )

    # --------------------------------------------------
    # 5. CALCULATE CLASS DISTRIBUTION
    # --------------------------------------------------

    # Exclude class 0 from the percentage denominator.
    valid = prediction != 0
    valid_count = int(valid.sum())

    print("\nPREDICTED LAND-COVER DISTRIBUTION")
    print("-" * 48)

    if valid_count == 0:
        raise ValueError(
            "The model predicted no valid land-cover pixels."
        )

    for class_id, name in CLASS_NAMES.items():
        count = int(np.count_nonzero(prediction == class_id))

        if class_id == 0:
            continue

        percentage = 100.0 * count / valid_count

        print(
            f"{name:12s}: {count:8,} pixels "
            f"({percentage:6.2f}%)"
        )

    print(f"\nValid classified pixels: {valid_count:,}")
    print(f"Prediction raster: {output_raster}")

    # --------------------------------------------------
    # 6. SAVE COLOUR-CODED MAP
    # --------------------------------------------------

    cmap = ListedColormap(COLORS)

    fig, ax = plt.subplots(figsize=(9, 7))

    ax.imshow(
        prediction,
        cmap=cmap,
        vmin=0,
        vmax=4,
        interpolation="nearest",
    )

    ax.set_title("UrbanGreen AI - Land-Cover Prediction")
    ax.set_xlabel("Pixel column")
    ax.set_ylabel("Pixel row")

    legend_items = [
        Patch(facecolor=COLORS[i], label=CLASS_NAMES[i])
        for i in range(5)
    ]

    ax.legend(handles=legend_items, loc="upper right", fontsize=8)

    fig.tight_layout()
    fig.savefig(output_map, dpi=180, bbox_inches="tight")
    plt.close(fig)

    print(f"Prediction map: {output_map}")
    print("\nPrediction completed.")
    print(
        "Caution: The model was trained on Yelahanka data. "
        "Mysuru results are preliminary and require independent validation."
    )


if __name__ == "__main__":
    main()