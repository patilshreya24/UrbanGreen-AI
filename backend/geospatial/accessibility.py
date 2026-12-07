import osmnx as ox
import networkx as nx
import geopandas as gpd

from backend.geospatial.park_data import fetch_green_spaces


def calculate_accessibility(latitude, longitude, distance=3000):
    """
    Calculate walking distance from locations in a city
    to the nearest mapped green space.
    """

    # Step 1: Download the walking network.
    graph = ox.graph_from_point(
        (latitude, longitude),
        dist=distance,
        network_type="walk",
        simplify=True,
    )

    # Step 2: Retrieve parks and green spaces.
    parks = fetch_green_spaces(
        latitude,
        longitude,
        distance,
    )

    if parks.empty:
        raise ValueError(
            "No green spaces were found in this study area."
        )

    # Step 3: Find a representative point inside each park.
    park_points = parks.geometry.representative_point()

    # Step 4: Find the nearest walking-network node for each park.
    park_nodes = ox.distance.nearest_nodes(
        graph,
        X=park_points.x.to_numpy(),
        Y=park_points.y.to_numpy(),
    )

    # Remove duplicate park nodes.
    park_nodes = set(park_nodes)

    # Step 5: Convert the walking network into an undirected graph.
    walking_graph = graph.to_undirected()

    # Step 6: Calculate shortest walking distances
    # from every network node to its nearest park node.
    distances = nx.multi_source_dijkstra_path_length(
        walking_graph,
        sources=park_nodes,
        weight="length",
    )

    # Step 7: Convert network nodes into a GeoDataFrame.
    nodes = ox.graph_to_gdfs(
        graph,
        nodes=True,
        edges=False,
    )

    # Step 8: Attach walking distances.
    nodes["distance_to_park"] = nodes.index.map(
        lambda node: distances.get(node, float("inf"))
    )

    # Step 9: Classify accessibility.
    def classify_accessibility(distance):
        if distance <= 500:
            return "High"
        elif distance <= 1000:
            return "Moderate"
        else:
            return "Low"

    nodes["accessibility"] = nodes[
        "distance_to_park"
    ].apply(classify_accessibility)

    return nodes, parks

from backend.geospatial.accessibility_statistics import (
    calculate_accessibility_statistics,
)


def analyse_green_accessibility(latitude, longitude, distance=3000):
    """
    Run complete green-space accessibility analysis.
    """

    nodes, parks = calculate_accessibility(
        latitude=latitude,
        longitude=longitude,
        distance=distance,
    )

    statistics = calculate_accessibility_statistics(
        nodes,
        parks,
    )

    return {
        "statistics": statistics,
        "nodes": nodes,
        "parks": parks,
    }