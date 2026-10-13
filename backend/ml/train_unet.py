from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_FILE = (
    PROJECT_ROOT
    / "data"
    / "training"
    / "yelahanka_training_patches_4band.npz"
)

MODEL_DIR = PROJECT_ROOT / "data" / "models"

# Save the new model separately to preserve the original.
MODEL_FILE = MODEL_DIR / "unet_yelahanka_4band.pth"

INPUT_CHANNELS = 4
NUM_CLASSES = 5
BASE_CHANNELS = 16

BATCH_SIZE = 2
EPOCHS = 10
LEARNING_RATE = 0.001

DEVICE = torch.device("cpu")

CLASS_NAMES = {
    0: "ignored",
    1: "vegetation",
    2: "built_up",
    3: "water",
    4: "bare_land",
}

# Moderate the effect of very rare classes.
# This prevents rare-class weights from becoming excessively large.
MAX_CLASS_WEIGHT = 5.0


# ============================================================
# 2. DOUBLE CONVOLUTION BLOCK
# ============================================================

class DoubleConv(nn.Module):
    """Two convolution layers with batch normalisation and ReLU."""

    def __init__(self, in_channels, out_channels):
        super().__init__()

        self.layers = nn.Sequential(
            nn.Conv2d(
                in_channels,
                out_channels,
                kernel_size=3,
                padding=1,
                bias=False,
            ),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),

            nn.Conv2d(
                out_channels,
                out_channels,
                kernel_size=3,
                padding=1,
                bias=False,
            ),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
        )

    def forward(self, x):
        return self.layers(x)


# ============================================================
# 3. U-NET MODEL
# ============================================================

class UNet(nn.Module):
    """U-Net for pixel-level satellite land-cover segmentation."""

    def __init__(
        self,
        in_channels=4,
        num_classes=5,
        base=16,
    ):
        super().__init__()

        self.pool = nn.MaxPool2d(kernel_size=2)

        # Encoder
        self.enc1 = DoubleConv(in_channels, base)
        self.enc2 = DoubleConv(base, base * 2)
        self.enc3 = DoubleConv(base * 2, base * 4)
        self.enc4 = DoubleConv(base * 4, base * 8)

        # Bottleneck
        self.bottleneck = DoubleConv(
            base * 8,
            base * 16,
        )

        # Decoder
        self.up4 = nn.ConvTranspose2d(
            base * 16,
            base * 8,
            kernel_size=2,
            stride=2,
        )
        self.dec4 = DoubleConv(base * 16, base * 8)

        self.up3 = nn.ConvTranspose2d(
            base * 8,
            base * 4,
            kernel_size=2,
            stride=2,
        )
        self.dec3 = DoubleConv(base * 8, base * 4)

        self.up2 = nn.ConvTranspose2d(
            base * 4,
            base * 2,
            kernel_size=2,
            stride=2,
        )
        self.dec2 = DoubleConv(base * 4, base * 2)

        self.up1 = nn.ConvTranspose2d(
            base * 2,
            base,
            kernel_size=2,
            stride=2,
        )
        self.dec1 = DoubleConv(base * 2, base)

        self.output = nn.Conv2d(
            base,
            num_classes,
            kernel_size=1,
        )

    def forward(self, x):

        # Encoder
        e1 = self.enc1(x)
        e2 = self.enc2(self.pool(e1))
        e3 = self.enc3(self.pool(e2))
        e4 = self.enc4(self.pool(e3))

        b = self.bottleneck(self.pool(e4))

        # Decoder: align spatial dimensions before skip connections.
        d4 = self.up4(b)
        d4 = torch.nn.functional.interpolate(
            d4,
            size=e4.shape[2:],
            mode="bilinear",
            align_corners=False,
        )
        d4 = self.dec4(torch.cat([d4, e4], dim=1))

        d3 = self.up3(d4)
        d3 = torch.nn.functional.interpolate(
            d3,
            size=e3.shape[2:],
            mode="bilinear",
            align_corners=False,
        )
        d3 = self.dec3(torch.cat([d3, e3], dim=1))

        d2 = self.up2(d3)
        d2 = torch.nn.functional.interpolate(
            d2,
            size=e2.shape[2:],
            mode="bilinear",
            align_corners=False,
        )
        d2 = self.dec2(torch.cat([d2, e2], dim=1))

        d1 = self.up1(d2)
        d1 = torch.nn.functional.interpolate(
            d1,
            size=e1.shape[2:],
            mode="bilinear",
            align_corners=False,
        )
        d1 = self.dec1(torch.cat([d1, e1], dim=1))

        return self.output(d1)


# ============================================================
# 4. CALCULATE CLASS WEIGHTS
# ============================================================

def calculate_class_weights(labels):
    """
    Calculate inverse-frequency weights for classes 1-4.

    Class 0 is ignored by the loss function.
    Rare-class weights are capped to reduce instability.
    """

    valid_labels = labels[
        (labels >= 1) & (labels < NUM_CLASSES)
    ]

    if valid_labels.size == 0:
        raise ValueError(
            "No valid land-cover labels were found."
        )

    counts = np.bincount(
        valid_labels.astype(np.int64),
        minlength=NUM_CLASSES,
    )

    valid_counts = counts[1:NUM_CLASSES].astype(np.float64)

    if np.any(valid_counts == 0):
        missing = [
            CLASS_NAMES[class_id]
            for class_id in range(1, NUM_CLASSES)
            if counts[class_id] == 0
        ]

        raise ValueError(
            "Cannot calculate class weights. "
            f"Missing training classes: {missing}"
        )

    total_valid = valid_counts.sum()
    number_of_classes = len(valid_counts)

    # Inverse-frequency weighting.
    weights = total_valid / (
        number_of_classes * valid_counts
    )

    # Prevent very large weights from destabilising training.
    weights = np.minimum(
        weights,
        MAX_CLASS_WEIGHT,
    )

    # Normalize weights so their average is 1.
    weights = weights / weights.mean()

    # CrossEntropyLoss expects a weight for every output class.
    full_weights = np.ones(
        NUM_CLASSES,
        dtype=np.float32,
    )

    full_weights[0] = 0.0
    full_weights[1:NUM_CLASSES] = weights.astype(
        np.float32
    )

    return counts, torch.tensor(
        full_weights,
        dtype=torch.float32,
    )


# ============================================================
# 5. TRAINING FUNCTION
# ============================================================

def main():

    if not DATASET_FILE.exists():
        raise FileNotFoundError(
            f"Training dataset not found: {DATASET_FILE}"
        )

    # Load prepared satellite patches and labels.
    with np.load(DATASET_FILE) as dataset:
        images = dataset["images"].copy()
        labels = dataset["labels"].copy()

    print("Loaded training dataset")
    print(f"Image patches: {images.shape}")
    print(f"Label patches: {labels.shape}")

    # Convert NHWC image layout to NCHW.
    images = np.transpose(
        images,
        (0, 3, 1, 2),
    )

    x = torch.from_numpy(
        images.astype(np.float32)
    )

    y = torch.from_numpy(
        labels.astype(np.int64)
    )

    # Calculate class weights from training labels only.
    class_counts, class_weights = calculate_class_weights(
        labels
    )

    print("\nTRAINING CLASS DISTRIBUTION")
    print("-" * 45)

    for class_id in range(1, NUM_CLASSES):
        print(
            f"{CLASS_NAMES[class_id]:12s} "
            f"Pixels: {class_counts[class_id]:,} "
            f"| Weight: {class_weights[class_id].item():.3f}"
        )

    print("\nTraining configuration")
    print(f"Device: {DEVICE}")
    print(f"Training patches: {len(x)}")
    print(f"Epochs: {EPOCHS}")
    print(f"Batch size: {BATCH_SIZE}")
    print(f"Learning rate: {LEARNING_RATE}")

    training_data = TensorDataset(x, y)

    loader = DataLoader(
        training_data,
        batch_size=BATCH_SIZE,
        shuffle=True,
        num_workers=0,
    )

    model = UNet(
        in_channels=INPUT_CHANNELS,
        num_classes=NUM_CLASSES,
        base=BASE_CHANNELS,
    ).to(DEVICE)

    # Apply class weighting and ignore label 0.
    criterion = nn.CrossEntropyLoss(
        weight=class_weights.to(DEVICE),
        ignore_index=0,
    )

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=LEARNING_RATE,
    )

    print("\nStarting class-weighted training...\n")

    for epoch in range(EPOCHS):

        model.train()

        total_loss = 0.0
        total_batches = 0

        for batch_images, batch_labels in loader:

            batch_images = batch_images.to(DEVICE)
            batch_labels = batch_labels.to(DEVICE)

            optimizer.zero_grad()

            predictions = model(batch_images)

            loss = criterion(
                predictions,
                batch_labels,
            )

            loss.backward()
            optimizer.step()

            total_loss += loss.item()
            total_batches += 1

        average_loss = total_loss / max(
            total_batches,
            1,
        )

        print(
            f"Epoch {epoch + 1}/{EPOCHS} "
            f"- Weighted training loss: {average_loss:.4f}"
        )

    # Save the weighted model separately.
    MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    torch.save(
        {
            "model_state_dict": model.state_dict(),
            "input_channels": INPUT_CHANNELS,
            "num_classes": NUM_CLASSES,
            "base_channels": BASE_CHANNELS,
            "class_names": CLASS_NAMES,
            "class_weights": class_weights.tolist(),
            "epochs": EPOCHS,
            "learning_rate": LEARNING_RATE,
        },
        MODEL_FILE,
    )

    print("\nClass-weighted training completed!")
    print(f"New model saved to: {MODEL_FILE}")

    print(
        "\nIMPORTANT: Training loss alone does not measure "
        "prediction accuracy."
    )

    print(
        "Evaluate this model against the reference labels "
        "before deciding whether it improved."
    )


if __name__ == "__main__":
    main()