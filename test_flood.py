from backend.geospatial.flood_susceptibility import generate_flood_susceptibility

landcover_path = (
    "data/satellite/processed/locations/Yelahanka/"
    "ccb2ddb0-5faa-4fae-8091-26738dbda2ac/"
    "landcover_prediction.tif"
)

dem_path = "data/satellite/raw/dem/yelahanka_dem.tif"

output_dir = "data/satellite/processed/flood_susceptibility/Yelahanka"

print("Generating flood susceptibility map...")

result = generate_flood_susceptibility(
    landcover_path,
    dem_path,
    output_dir
)

print("\nFLOOD SUSCEPTIBILITY RESULTS")
print("-" * 40)

print("Total pixels:", result["total_pixels"])

for zone, values in result["zones"].items():
    print(
        zone,
        ":", values["pixels"],
        "pixels (", values["percentage"], "%)"
    )

print(
    "Average susceptibility:",
    result["average_susceptibility"]
)

print("\nMap saved at:", result["map_path"])
print("Raster saved at:", result["raster_path"])