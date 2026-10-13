from pathlib import Path

import numpy as np
import rasterio
from sklearn.metrics import (
    confusion_matrix,
    classification_report,
    accuracy_score,
    f1_score,
)


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data" / "satellite" / "processed"

LABEL_FILE = DATA_DIR / "yelahanka_labels_10m.tif"

# Four-band U-Net prediction
PREDICTION_FILE = DATA_DIR / "yelahanka_landcover_prediction_4band.tif"

# Save a separate report to preserve the earlier evaluation
OUTPUT_FILE = DATA_DIR / "yelahanka_evaluation_4band_report.txt"

CLASS_IDS = [1, 2, 3, 4]

CLASS_NAMES = [
    "Vegetation",
    "Built-up",
    "Water",
    "Bare land",
]


def main():
    # Verify that both rasters exist.
    for path in (LABEL_FILE, PREDICTION_FILE):
        if not path.exists():
            raise FileNotFoundError(
                f"Required raster not found: {path}"
            )

    # Read reference labels.
    with rasterio.open(LABEL_FILE) as src:
        reference = src.read(1)
        reference_crs = src.crs
        reference_transform = src.transform
        reference_shape = src.shape

    # Read four-band model predictions.
    with rasterio.open(PREDICTION_FILE) as src:
        prediction = src.read(1)

        if (
            src.crs != reference_crs
            or src.transform != reference_transform
            or src.shape != reference_shape
        ):
            raise ValueError(
                "Reference and prediction rasters are not aligned."
            )

    # Evaluate only pixels with valid reference labels.
    valid = np.isin(reference, CLASS_IDS)

    y_true = reference[valid]
    y_pred = prediction[valid]

    if len(y_true) == 0:
        raise ValueError("No valid reference pixels were found.")

    # Calculate evaluation metrics.
    matrix = confusion_matrix(
        y_true,
        y_pred,
        labels=CLASS_IDS,
    )

    accuracy = accuracy_score(y_true, y_pred)

    macro_f1 = f1_score(
        y_true,
        y_pred,
        labels=CLASS_IDS,
        average="macro",
        zero_division=0,
    )

    report = classification_report(
        y_true,
        y_pred,
        labels=CLASS_IDS,
        target_names=CLASS_NAMES,
        zero_division=0,
        digits=4,
    )

    # Prepare the evaluation report.
    lines = []

    lines.append("URBANGREEN AI - FOUR-BAND U-NET EVALUATION")
    lines.append("=" * 60)

    lines.append("Input bands: Blue, Green, Red, Near-infrared")
    lines.append("Model: Four-band U-Net")
    lines.append(f"Reference pixels evaluated: {len(y_true):,}")
    lines.append(f"Overall accuracy: {accuracy:.4f}")
    lines.append(f"Macro F1-score: {macro_f1:.4f}")

    lines.append("\nConfusion matrix")
    lines.append(
        "Rows = reference classes; columns = predicted classes"
    )
    lines.append("Class order: " + ", ".join(CLASS_NAMES))
    lines.append(str(matrix))

    lines.append("\nPer-class classification report")
    lines.append(report)

    lines.append(
        "\nIMPORTANT LIMITATIONS:"
        "\n1. The model was trained on patches from this same study area."
        "\n2. This evaluation is diagnostic, not an independent test."
        "\n3. Reference labels originate from WorldCover 2021, while"
        "\n   Sentinel-2 imagery is from 2026."
        "\n4. The results should not be interpreted as verified"
        "\n   real-world land-cover accuracy."
    )

    result = "\n".join(lines)

    print(result)

    OUTPUT_FILE.write_text(
        result,
        encoding="utf-8",
    )

    print(f"\nReport saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()