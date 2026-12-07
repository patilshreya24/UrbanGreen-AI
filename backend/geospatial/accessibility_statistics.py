def calculate_accessibility_statistics(nodes, parks):
    """
    Calculate green-space accessibility statistics
    from walking-network nodes.
    """

    total_locations = len(nodes)

    if total_locations == 0:
        raise ValueError("No walking-network locations available.")

    high_count = int(
        (nodes["accessibility"] == "High").sum()
    )

    moderate_count = int(
        (nodes["accessibility"] == "Moderate").sum()
    )

    low_count = int(
        (nodes["accessibility"] == "Low").sum()
    )

    statistics = {
        "total_locations": total_locations,

        "high_accessibility": {
            "count": high_count,
            "percentage": round(
                high_count / total_locations * 100, 2
            ),
        },

        "moderate_accessibility": {
            "count": moderate_count,
            "percentage": round(
                moderate_count / total_locations * 100, 2
            ),
        },

        "low_accessibility": {
            "count": low_count,
            "percentage": round(
                low_count / total_locations * 100, 2
            ),
        },

        "total_green_spaces": len(parks),
    }

    return statistics