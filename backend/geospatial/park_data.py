import osmnx as ox
import geopandas as gpd


def fetch_green_spaces(latitude, longitude, distance=3000):
    """
    Retrieve parks and green spaces from OpenStreetMap
    within the specified distance of a location.
    """

    tags = {
        "leisure": ["park", "garden", "nature_reserve"],
        "landuse": ["recreation_ground"],
        "natural": ["wood"],
    }

    try:
        green_spaces = ox.features_from_point(
            center_point=(latitude, longitude),
            tags=tags,
            dist=distance,
        )

        if green_spaces.empty:
            return gpd.GeoDataFrame(
                geometry=[],
                crs="EPSG:4326"
            )

        # Keep polygon-based green spaces.
        green_spaces = green_spaces[
            green_spaces.geometry.geom_type.isin(
                ["Polygon", "MultiPolygon"]
            )
        ].copy()

        return green_spaces

    except Exception as error:
        raise RuntimeError(
            f"Could not retrieve green spaces: {error}"
        )