import argparse
from pathlib import Path

import rasterio


PROJECT_ROOT = Path(__file__).resolve().parents[2]

LOCATIONS_DIR = (
    PROJECT_ROOT
    / "data"
    / "satellite"
    / "locations"
)

REQUIRED_BANDS = {
    "B02": "*_B02_10m.jp2",
    "B03": "*_B03_10m.jp2",
    "B04": "*_B04_10m.jp2",
    "B08": "*_B08_10m.jp2",
}


def inspect_location(location: str) -> None:
    location_dir = LOCATIONS_DIR / location

    if not location_dir.exists():
        raise FileNotFoundError(
            f"Location folder not found: {location_dir}"
        )

    product_dirs = [
        path
        for path in location_dir.iterdir()
        if path.is_dir()
    ]

    if not product_dirs:
        raise FileNotFoundError(
            f"No product directory found in {location_dir}"
        )

    # Use the most recently modified product directory.
    product_dir = max(
        product_dirs,
        key=lambda path: path.stat().st_mtime,
    )

    print(f"Location: {location}")
    print(f"Product directory: {product_dir}")
    print()

    reference = None

    for band, pattern in REQUIRED_BANDS.items():
        matches = list(product_dir.glob(pattern))

        if len(matches) != 1:
            raise FileNotFoundError(
                f"Expected exactly one {band} image, "
                f"but found {len(matches)} in {product_dir}"
            )

        image_path = matches[0]

        with rasterio.open(image_path) as src:
            current = {
                "shape": src.shape,
                "crs": src.crs,
                "transform": src.transform,
                "resolution": src.res,
                "dtype": src.dtypes[0],
                "nodata": src.nodata,
                "bounds": src.bounds,
            }

            print(f"{band}: {image_path.name}")
            print(f"  Dimensions: {src.width} x {src.height}")
            print(f"  CRS: {src.crs}")
            print(f"  Resolution: {src.res}")
            print(f"  Data type: {src.dtypes[0]}")
            print(f"  NoData: {src.nodata}")

            if reference is None:
                reference = current
            else:
                aligned = (
                    current["shape"] == reference["shape"]
                    and current["crs"] == reference["crs"]
                    and current["transform"] == reference["transform"]
                )

                if not aligned:
                    raise ValueError(
                        f"{band} is not aligned with the other bands. "
                        "The bands must be aligned before stacking."
                    )

                print("  Grid alignment: OK")

            print()

    print("SUCCESS: All four bands are readable and aligned.")
    print("The imagery is ready for the next processing stage.")


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Inspect downloaded Sentinel-2 bands "
            "for a selected location."
        )
    )

    parser.add_argument(
        "--location",
        required=True,
        help="Location folder, e.g. Mysuru_Karnataka",
    )

    args = parser.parse_args()

    inspect_location(args.location)


if __name__ == "__main__":
    main()