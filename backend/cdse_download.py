import argparse
import asyncio
import re
from pathlib import Path
from urllib.parse import quote

import httpx

from backend.cdse_auth import get_access_token


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DOWNLOAD_ROOT = (
    PROJECT_ROOT
    / "data"
    / "satellite"
    / "locations"
)

ODATA_ROOT = (
    "https://catalogue.dataspace.copernicus.eu/odata/v1"
)

DOWNLOAD_ROOT_URL = (
    "https://download.dataspace.copernicus.eu/odata/v1"
)

REQUIRED_BANDS = ("B02", "B03", "B04", "B08")


# ============================================================
# LOCATION UTILITIES
# ============================================================

def safe_location_name(name: str) -> str:
    """Convert a location name into a safe folder name."""

    cleaned = re.sub(
        r"[^a-zA-Z0-9_-]+",
        "_",
        name.strip(),
    )

    cleaned = cleaned.strip("_")

    if not cleaned:
        raise ValueError(
            "Please provide a valid location name."
        )

    return cleaned[:80]


# ============================================================
# COPERNICUS ODATA HELPERS
# ============================================================

async def get_json(
    client: httpx.AsyncClient,
    url: str,
    headers: dict,
) -> dict:
    """Request JSON data from Copernicus."""

    response = await client.get(
        url,
        headers=headers,
    )

    response.raise_for_status()

    return response.json()


async def list_folder(
    client: httpx.AsyncClient,
    url: str,
    headers: dict,
) -> list[dict]:
    """List all immediate entries in a Copernicus folder."""

    results = []
    next_url = url

    while next_url:
        data = await get_json(
            client,
            next_url,
            headers,
        )

        # OData responses use 'value'; some Nodes responses
        # use 'result'.
        entries = data.get(
            "value",
            data.get("result", []),
        )

        results.extend(entries)

        # Follow pagination if the endpoint supplies it.
        next_url = data.get("@odata.nextLink")

    return results


async def find_child(
    client: httpx.AsyncClient,
    parent_url: str,
    child_name: str,
    headers: dict,
) -> dict:
    """Find a named child inside a Copernicus folder."""

    children = await list_folder(
        client,
        parent_url,
        headers,
    )

    child = next(
        (
            item
            for item in children
            if item.get("Name") == child_name
        ),
        None,
    )

    if child is None:
        available = [
            item.get("Name")
            for item in children
        ]

        raise FileNotFoundError(
            f"Could not find {child_name!r}. "
            f"Available entries: {available}"
        )

    return child


def child_nodes_url(
    parent_url: str,
    child_name: str,
) -> str:
    """Build the URL for a named child node."""

    encoded_name = quote(
        child_name,
        safe="",
    )

    return (
        f"{parent_url}"
        f"({encoded_name})/Nodes"
    )


# ============================================================
# DOWNLOAD HELPER
# ============================================================

async def download_file(
    client: httpx.AsyncClient,
    url: str,
    headers: dict,
    destination: Path,
) -> None:
    """Stream a file to disk without loading it all into memory."""

    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary = destination.with_suffix(
        destination.suffix + ".part"
    )

    try:
        async with client.stream(
            "GET",
            url,
            headers=headers,
        ) as response:

            response.raise_for_status()

            with temporary.open("wb") as output:
                async for chunk in response.aiter_bytes():
                    output.write(chunk)

        temporary.replace(destination)

    finally:
        if temporary.exists():
            temporary.unlink()


# ============================================================
# PRODUCT IDENTIFICATION
# ============================================================

async def resolve_product_uuid(
    client: httpx.AsyncClient,
    product_id: str,
    headers: dict,
) -> str:
    """
    Resolve either an OData UUID or a Sentinel-2 product name
    to the actual Copernicus OData product UUID.
    """

    if re.fullmatch(
        r"[0-9a-fA-F-]{36}",
        product_id,
    ):
        url = (
            f"{ODATA_ROOT}/Products"
            f"({product_id})"
        )

        product = await get_json(
            client,
            url,
            headers,
        )

        return product["Id"]

    product_name = product_id.removesuffix(".SAFE")

    candidates = [
        f"{product_name}.SAFE",
        product_id,
    ]

    for candidate in dict.fromkeys(candidates):
        escaped_name = candidate.replace(
            "'",
            "''",
        )

        filter_value = quote(
            f"Name eq '{escaped_name}'",
            safe="()'=$",
        )

        url = (
            f"{ODATA_ROOT}/Products"
            f"?$filter={filter_value}"
        )

        data = await get_json(
            client,
            url,
            headers,
        )

        products = data.get("value", [])

        if products:
            return products[0]["Id"]

    raise FileNotFoundError(
        f"No OData product matched {product_id!r}. "
        "Check that the product ID or product name "
        "comes from the Copernicus catalogue."
    )


# ============================================================
# SENTINEL-2 BAND DOWNLOAD
# ============================================================

async def download_product_bands(
    product_id: str,
    location: str,
    bands: tuple[str, ...] = REQUIRED_BANDS,
) -> Path:
    """
    Download selected Sentinel-2 10 m bands.

    Output:
    data/satellite/locations/<location>/<product_uuid>/
    """

    requested_bands = tuple(
        dict.fromkeys(bands)
    )

    invalid_bands = (
        set(requested_bands)
        - set(REQUIRED_BANDS)
    )

    if invalid_bands:
        raise ValueError(
            f"Unsupported bands: {sorted(invalid_bands)}. "
            f"Allowed bands: {REQUIRED_BANDS}"
        )

    if not requested_bands:
        raise ValueError(
            "Select at least one satellite band."
        )

    location_folder = safe_location_name(location)

    token = await get_access_token()

    headers = {
        "Authorization": f"Bearer {token}"
    }

    timeout = httpx.Timeout(
        180.0,
        connect=30.0,
    )

    async with httpx.AsyncClient(
        timeout=timeout,
        follow_redirects=True,
    ) as client:

        # Resolve the catalogue identifier to its OData UUID.
        odata_id = await resolve_product_uuid(
            client,
            product_id,
            headers,
        )

        # Read the actual product name.
        product_url = (
            f"{ODATA_ROOT}/Products"
            f"({odata_id})"
        )

        product = await get_json(
            client,
            product_url,
            headers,
        )

        product_name = product.get(
            "Name",
            odata_id,
        )

        output_dir = (
            DOWNLOAD_ROOT
            / location_folder
            / odata_id
        )

        output_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        # Return immediately if all requested bands are already downloaded.
        existing_bands = list(output_dir.glob("*.jp2"))

        all_bands_cached = all(
           any(
             band_file.name.endswith(f"_{band}_10m.jp2")
             and band_file.stat().st_size > 0
             for band_file in existing_bands
           )
           for band in requested_bands
        )

        if all_bands_cached:
          print("All requested satellite bands are already cached.")
          return output_dir
        
        print(f"Location: {location}")
        print(f"Product: {product_name}")
        print(f"OData UUID: {odata_id}")
        print(f"Output folder: {output_dir}")

        # ----------------------------------------------------
        # Locate the SAFE product directory.
        # ----------------------------------------------------

        nodes_url = (
            f"{DOWNLOAD_ROOT_URL}/Products"
            f"({odata_id})/Nodes"
        )

        safe_folder = await find_child(
            client,
            nodes_url,
            product_name,
            headers,
        )

        safe_url = child_nodes_url(
            nodes_url,
            safe_folder["Name"],
        )

        # ----------------------------------------------------
        # Locate GRANULE.
        # ----------------------------------------------------

        granule_folder = await find_child(
            client,
            safe_url,
            "GRANULE",
            headers,
        )

        granule_url = child_nodes_url(
            safe_url,
            granule_folder["Name"],
        )

        granules = await list_folder(
            client,
            granule_url,
            headers,
        )

        if not granules:
            raise FileNotFoundError(
                "No granule folders were found "
                "in the selected product."
            )

        # Prefer the granule matching the product tile.
        tile_match = re.search(
            r"_T(\d{2}[A-Z]{3})_",
            product_name,
        )

        tile_id = (
            tile_match.group(1)
            if tile_match
            else None
        )

        selected_granule = next(
            (
                item
                for item in granules
                if (
                    tile_id
                    and tile_id in item.get("Name", "")
                )
            ),
            granules[0],
        )

        image_url = child_nodes_url(
            granule_url,
            selected_granule["Name"],
        )

        # ----------------------------------------------------
        # Locate IMG_DATA/R10m.
        # ----------------------------------------------------

        img_data = await find_child(
            client,
            image_url,
            "IMG_DATA",
            headers,
        )

        img_url = child_nodes_url(
            image_url,
            img_data["Name"],
        )

        resolution_folder = await find_child(
            client,
            img_url,
            "R10m",
            headers,
        )

        resolution_url = child_nodes_url(
            img_url,
            resolution_folder["Name"],
        )

        files = await list_folder(
            client,
            resolution_url,
            headers,
        )

        # ----------------------------------------------------
        # Download the requested bands.
        # ----------------------------------------------------

        downloaded = []

        for band in requested_bands:

            band_suffix = f"_{band}_10m.jp2"

            match = next(
                (
                    item
                    for item in files
                    if item.get(
                        "Name",
                        "",
                    ).endswith(band_suffix)
                ),
                None,
            )

            if match is None:
                raise FileNotFoundError(
                    f"Could not find the 10-metre "
                    f"{band} band in {product_name}."
                )

            filename = match["Name"]

            destination = (
                output_dir / filename
            )

            if (
                destination.exists()
                and destination.stat().st_size > 0
            ):
                print(
                    f"Already downloaded: {filename}"
                )

                downloaded.append(destination)
                continue

            # The node metadata must provide its actual URI.
            node_uri = (
                match.get("Nodes", {}).get("uri")
            )

            print("\nMatched band:")
            print(f"Band: {band}")
            print(f"Filename: {filename}")
            print(f"Node URI: {node_uri}")

            if not node_uri:
                raise ValueError(
                    f"No node URI was provided for "
                    f"{filename}. Inspect the Copernicus "
                    "node metadata before downloading."
                )

            # Do not assume a URL structure when the returned
            # URI can be used to identify the exact node.
            if not node_uri.endswith("/Nodes"):
                raise ValueError(
                    "Unexpected node URI format: "
                    f"{node_uri}"
                )

            file_url = (
                node_uri[:-len("/Nodes")]
                + "/$value"
            )

            print(f"Download URL: {file_url}")
            print(f"Downloading {band}: {filename}")

            await download_file(
                client,
                file_url,
                headers,
                destination,
            )

            print(f"Saved: {destination}")

            downloaded.append(destination)

        print(
            f"\nDownloaded or verified "
            f"{len(downloaded)} band(s)."
        )

        return output_dir


# ============================================================
# COMMAND-LINE INTERFACE
# ============================================================

def main():
    parser = argparse.ArgumentParser(
        description=(
            "Download Sentinel-2 10 m bands "
            "from Copernicus Data Space."
        )
    )

    parser.add_argument(
        "--product-id",
        required=True,
        help=(
            "Copernicus product UUID or Sentinel-2 "
            "product name from the catalogue."
        ),
    )

    parser.add_argument(
        "--location",
        required=True,
        help=(
            "Location name, for example "
            "Mysuru_Karnataka."
        ),
    )

    parser.add_argument(
        "--bands",
        nargs="+",
        choices=REQUIRED_BANDS,
        default=list(REQUIRED_BANDS),
        help=(
            "Bands to download. Defaults to "
            "B02 B03 B04 B08."
        ),
    )

    args = parser.parse_args()

    try:
        asyncio.run(
            download_product_bands(
                product_id=args.product_id,
                location=args.location,
                bands=tuple(args.bands),
            )
        )

    except (
        httpx.HTTPError,
        ValueError,
        FileNotFoundError,
        KeyError,
    ) as error:
        raise SystemExit(
            f"Download failed: {error}"
        ) from error


if __name__ == "__main__":
    main()