from pathlib import Path

import rasterio


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data" / "satellite" / "processed"

BANDS = {
    "Blue (B02)": DATA_DIR / "yelahanka_b02_10m.tif",
    "Green (B03)": DATA_DIR / "yelahanka_b03_10m.tif",
    "Red (B04)": DATA_DIR / "yelahanka_b04_10m.tif",
    "Near-infrared (B08)": DATA_DIR / "yelahanka_b08_10m.tif",
}


def main():
    reference = None

    print("URBANGREEN AI - FOUR-BAND ALIGNMENT CHECK")
    print("=" * 55)

    for band_name, path in BANDS.items():
        if not path.exists():
            raise FileNotFoundError(
                f"Missing band file: {path}"
            )

        with rasterio.open(path) as src:
            current = {
                "shape": (src.height, src.width),
                "crs": src.crs,
                "transform": src.transform,
                "bounds": src.bounds,
                "resolution": src.res,
            }

            print(f"\n{band_name}")
            print(f"  File: {path.name}")
            print(f"  Dimensions: {src.width} x {src.height}")
            print(f"  CRS: {src.crs}")
            print(f"  Resolution: {src.res}")
            print(f"  Bounds: {src.bounds}")

            if reference is None:
                reference = current
            else:
                if current != reference:
                    raise ValueError(
                        f"{band_name} does not match the "
                        "reference band's grid."
                    )

    print("\nSUCCESS: All four bands share the same grid.")


if __name__ == "__main__":
    main()