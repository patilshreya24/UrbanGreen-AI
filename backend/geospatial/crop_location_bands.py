import argparse
from pathlib import Path

import rasterio
from rasterio.windows import from_bounds, Window
from pyproj import Transformer


PROJECT_ROOT = Path(__file__).resolve().parents[2]

LOCATIONS_DIR = (
    PROJECT_ROOT / "data" / "satellite" / "locations"
)

OUTPUT_DIR = (
    PROJECT_ROOT / "data" / "satellite" / "processed" / "locations"
)

BANDS = {
    "B02": "*_B02_10m.jp2",
    "B03": "*_B03_10m.jp2",
    "B04": "*_B04_10m.jp2",
    "B08": "*_B08_10m.jp2",
}


def crop_location(
    location,
    latitude,
    longitude,
    radius_km,
    product_name=None,
):

    location_dir = LOCATIONS_DIR / location

    if not location_dir.exists():
        raise FileNotFoundError(
            f"Location folder not found: {location_dir}"
        )

    product_dirs = [
        path for path in location_dir.iterdir()
        if path.is_dir()
    ]

    if not product_dirs:
        raise FileNotFoundError(
            f"No downloaded product found for {location}"
        )

    if product_name:
       product_dir = location_dir / product_name

       if not product_dir.exists() or not product_dir.is_dir():
          raise FileNotFoundError(
            f"Requested product folder not found: {product_dir}"
          )
    else:
       product_dir = max(
          product_dirs,
          key=lambda path: path.stat().st_mtime
       )

    band_paths = {}

    for band, pattern in BANDS.items():
        matches = list(product_dir.glob(pattern))

        if len(matches) != 1:
            raise FileNotFoundError(
                f"Expected one {band} image; found {len(matches)}"
            )

        band_paths[band] = matches[0]

    with rasterio.open(band_paths["B02"]) as reference:

        transformer = Transformer.from_crs(
            "EPSG:4326",
            reference.crs,
            always_xy=True
        )

        center_x, center_y = transformer.transform(
            longitude, latitude
        )

        radius_m = radius_km * 1000

        left = center_x - radius_m
        right = center_x + radius_m
        bottom = center_y - radius_m
        top = center_y + radius_m

        window = from_bounds(
            left, bottom, right, top,
            transform=reference.transform
        )

        window = window.round_offsets().round_lengths()

        image_window = Window(
            0, 0, reference.width, reference.height
        )

        window = window.intersection(image_window)

        if window.width <= 0 or window.height <= 0:
            raise ValueError(
                "The selected area does not overlap the satellite image."
            )

        output_transform = reference.window_transform(window)
        output_crs = reference.crs

        width = int(window.width)
        height = int(window.height)

    output_folder = (
        OUTPUT_DIR / location / product_dir.name
    )

    output_folder.mkdir(parents=True, exist_ok=True)

    output_path = (
        output_folder / f"{location.lower()}_4band_10m.tif"
    )

    with rasterio.open(
        output_path,
        "w",
        driver="GTiff",
        width=width,
        height=height,
        count=4,
        dtype="uint16",
        crs=output_crs,
        transform=output_transform,
        compress="lzw"
    ) as destination:

        for index, (band, path) in enumerate(
            band_paths.items(), start=1
        ):

            with rasterio.open(path) as source:

                if source.crs != output_crs:
                    raise ValueError(
                        f"{band} has a different coordinate system."
                    )

                if source.transform != rasterio.open(
                    band_paths["B02"]
                ).transform:
                    raise ValueError(
                        f"{band} is not aligned with B02."
                    )

                data = source.read(1, window=window)

                destination.write(data, index)

                print(
                    f"Added {band}: {data.shape[1]} x "
                    f"{data.shape[0]} pixels"
                )

    print("\nSUCCESS: Satellite imagery cropped!")
    print(f"Location: {location}")
    print(f"Study area: approximately {radius_km * 2} km x "
          f"{radius_km * 2} km")
    print(f"Output: {output_path}")


def main():

    parser = argparse.ArgumentParser(
        description="Crop Sentinel-2 imagery for a selected location."
    )

    parser.add_argument("--location", required=True)
    parser.add_argument("--latitude", type=float, required=True)
    parser.add_argument("--longitude", type=float, required=True)
    parser.add_argument("--radius-km", type=float, default=2)
    parser.add_argument("--product-name", type=str, default=None)

    args = parser.parse_args()

    if not -90 <= args.latitude <= 90:
        parser.error("Latitude must be between -90 and 90.")

    if not -180 <= args.longitude <= 180:
        parser.error("Longitude must be between -180 and 180.")

    if args.radius_km <= 0:
        parser.error("Radius must be greater than zero.")

    crop_location(
     args.location,
     args.latitude,
     args.longitude,
     args.radius_km,
     args.product_name,
)


if __name__ == "__main__":
    main()