from datetime import date, timedelta
import math

import httpx


STAC_SEARCH_URL = "https://stac.dataspace.copernicus.eu/v1/search"


async def search_sentinel2(
    latitude: float,
    longitude: float,
    radius_km: float = 2.0,
    start_date: str | None = None,
    end_date: str | None = None,
    max_cloud_cover: float = 20.0,
    limit: int = 5,
):
    """
    Search Copernicus for Sentinel-2 Level-2A imagery.

    This function searches for imagery intersecting the requested area.
    It does not download satellite bands or run the U-Net model.
    """

    if not -90 <= latitude <= 90:
        raise ValueError("Latitude must be between -90 and 90.")

    if not -180 <= longitude <= 180:
        raise ValueError("Longitude must be between -180 and 180.")

    if not 0 < radius_km <= 50:
        raise ValueError(
            "Radius must be greater than 0 and at most 50 km."
        )

    if not 0 <= max_cloud_cover <= 100:
        raise ValueError(
            "Maximum cloud cover must be between 0 and 100."
        )

    if not 1 <= limit <= 20:
        raise ValueError("Result limit must be between 1 and 20.")

    today = date.today()

    if end_date is None:
        end_date = today.isoformat()

    if start_date is None:
        start_date = (today - timedelta(days=365)).isoformat()

    if start_date > end_date:
        raise ValueError("Start date must not be after end date.")

    latitude_delta = radius_km / 111.0

    longitude_scale = max(
        abs(math.cos(math.radians(latitude))),
        0.01,
    )
    longitude_delta = radius_km / (111.0 * longitude_scale)

    south = max(-90.0, latitude - latitude_delta)
    north = min(90.0, latitude + latitude_delta)
    west = max(-180.0, longitude - longitude_delta)
    east = min(180.0, longitude + longitude_delta)

    area_of_interest = {
        "type": "Polygon",
        "coordinates": [[
            [west, south],
            [east, south],
            [east, north],
            [west, north],
            [west, south],
        ]],
    }

    search_payload = {
        "collections": ["sentinel-2-l2a"],
        "intersects": area_of_interest,
        "datetime": (
            f"{start_date}T00:00:00Z/"
            f"{end_date}T23:59:59Z"
        ),
        "query": {
            "eo:cloud_cover": {
                "lte": max_cloud_cover,
            }
        },
        "limit": limit,
        "sortby": [
            {
                "field": "properties.datetime",
                "direction": "desc",
            }
        ],
    }

    async with httpx.AsyncClient(timeout=45.0) as client:
        response = await client.post(
            STAC_SEARCH_URL,
            json=search_payload,
        )
        response.raise_for_status()
        catalogue_data = response.json()

    results = []

    for item in catalogue_data.get("features", []):
        properties = item.get("properties", {})
        assets = item.get("assets", {})

        asset_details = {}

        for name, asset in assets.items():
            asset_details[name] = {
                "href": asset.get("href"),
                "type": asset.get("type"),
                "title": asset.get("title"),
                "roles": asset.get("roles", []),
            }

        results.append({
            "product_id": item.get("id"),
            "stac_item_id": item.get("id"),
"collection_id": item.get("collection"),
"assets": asset_details,
            "collection": item.get("collection"),
            "acquisition_datetime": properties.get("datetime"),
            "cloud_cover_percent": properties.get(
                "eo:cloud_cover"
            ),
            "bounding_box": item.get("bbox"),
            "assets": asset_details,
            "self_link": next(
                (
                    link.get("href")
                    for link in item.get("links", [])
                    if link.get("rel") == "self"
                ),
                None,
            ),
        })

    return {
        "source": "Copernicus Data Space Ecosystem",
        "satellite": "Sentinel-2",
        "product_level": "Level-2A",
        "search_location": {
            "latitude": latitude,
            "longitude": longitude,
        },
        "search_radius_km": radius_km,
        "date_range": {
            "start": start_date,
            "end": end_date,
        },
        "maximum_cloud_cover_percent": max_cloud_cover,
        "results_count": len(results),
        "results": results,
    }