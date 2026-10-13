from pathlib import Path

import httpx
import numpy as np
import rasterio

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from backend.geospatial.satellite_catalog import search_sentinel2
from backend.geospatial.location_pipeline import analyse_location

from fastapi.responses import FileResponse

PROJECT_ROOT = Path(__file__).resolve().parents[2]

PREDICTION_FILE = (
    PROJECT_ROOT
    / "data"
    / "satellite"
    / "processed"
    / "yelahanka_landcover_prediction_4band.tif"
)

MYSURU_DIR = (
    PROJECT_ROOT
    / "data"
    / "satellite"
    / "processed"
    / "locations"
    / "Mysuru_Karnataka"
    / "d72f7b21-be44-474f-a696-7d61fa5666e4"
)

MYSURU_NDVI_FILE = MYSURU_DIR / "mysuru_ndvi.tif"
MYSURU_PREDICTION_FILE = MYSURU_DIR / "landcover_prediction.tif"
MYSURU_NDVI_MAP = MYSURU_DIR / "mysuru_ndvi.png"
MYSURU_LANDCOVER_MAP = MYSURU_DIR / "landcover_prediction.png"


LAND_COVER_CLASSES = {
    1: {"name": "vegetation", "label": "Vegetation"},
    2: {"name": "built_up", "label": "Built-up"},
    3: {"name": "water", "label": "Water"},
    4: {"name": "bare_land", "label": "Bare land"},
}


app = FastAPI(
    title="UrbanGreen AI",
    description=(
        "Deep-learning-powered urban green-space "
        "analysis and planning intelligence."
    ),
    version="0.3.0",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "project": "UrbanGreen AI",
        "status": "running",
        "message": "Urban planning intelligence API is ready.",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "deep_learning_model": "trained",
        "model": "four_band_unet",
        "satellite_pipeline": "partially_connected",
    }


@app.get("/api/v1")
def api_information():
    return {
        "name": "UrbanGreen AI",
        "capabilities": [
            "Satellite imagery analysis",
            "Deep-learning land-cover segmentation",
            "Green-space assessment",
            "Urban planning recommendations",
            "Historical land-cover analysis",
        ],
        "implementation_status": "development",
    }


def read_landcover_stats(prediction_file: Path):
    if not prediction_file.exists():
        raise HTTPException(
            status_code=503,
            detail="The land-cover prediction raster is unavailable.",
        )

    try:
        with rasterio.open(prediction_file) as src:
            prediction = src.read(1)
    except rasterio.errors.RasterioError as error:
        raise HTTPException(
            status_code=500,
            detail="Could not read the prediction raster.",
        ) from error

    valid_pixels = np.isin(
        prediction,
        list(LAND_COVER_CLASSES.keys()),
    )

    total = int(valid_pixels.sum())

    if total == 0:
        raise HTTPException(
            status_code=500,
            detail="No valid land-cover predictions were found.",
        )

    classes = {}

    for class_id, info in LAND_COVER_CLASSES.items():
        count = int(np.count_nonzero(prediction == class_id))

        classes[info["name"]] = {
            "label": info["label"],
            "pixels": count,
            "percentage": round(count / total * 100, 2),
        }

    return {
        "total_valid_pixels": total,
        "land_cover": classes,
    }


@app.get("/api/v1/landcover/stats")
def landcover_statistics():
    stats = read_landcover_stats(PREDICTION_FILE)

    return {
        "study_area": "Yelahanka, Bengaluru",
        "model": "Four-band U-Net",
        "status": "preliminary",
        "independently_validated": False,
        **stats,
    }


@app.get("/api/v1/locations/Mysuru_Karnataka/analysis")
def mysuru_analysis():
    """Return precomputed NDVI and land-cover analysis for Mysuru."""

    for path in [
        MYSURU_NDVI_FILE,
        MYSURU_PREDICTION_FILE,
        MYSURU_NDVI_MAP,
        MYSURU_LANDCOVER_MAP,
    ]:
        if not path.exists():
            raise HTTPException(
                status_code=503,
                detail=f"Required analysis output is missing: {path.name}",
            )

    try:
        with rasterio.open(MYSURU_NDVI_FILE) as src:
            ndvi = src.read(1).astype(np.float32)
            nodata = src.nodata

        if nodata is not None:
            valid_ndvi = ndvi[ndvi != nodata]
        else:
            valid_ndvi = ndvi[np.isfinite(ndvi)]

        valid_ndvi = valid_ndvi[np.isfinite(valid_ndvi)]

        if valid_ndvi.size == 0:
            raise HTTPException(
                status_code=500,
                detail="No valid NDVI pixels were found.",
            )

        stats = read_landcover_stats(MYSURU_PREDICTION_FILE)

    except rasterio.errors.RasterioError as error:
        raise HTTPException(
            status_code=500,
            detail="Could not read Mysuru analysis files.",
        ) from error

    return {
        "study_area": "Mysuru, Karnataka",
        "model": "Four-band U-Net",
        "status": "preliminary",
        "independently_validated": False,
        "ndvi": {
            "mean": round(float(valid_ndvi.mean()), 4),
            "minimum": round(float(valid_ndvi.min()), 4),
            "maximum": round(float(valid_ndvi.max()), 4),
            "pixels_above_0_30_percentage": round(
                float(np.count_nonzero(valid_ndvi >= 0.30))
                / valid_ndvi.size * 100,
                2,
            ),
        },
        **stats,
        "maps": {
            "ndvi": "/api/v1/locations/Mysuru_Karnataka/maps/ndvi",
            "landcover": "/api/v1/locations/Mysuru_Karnataka/maps/landcover",
        },
    }


@app.get("/api/v1/locations/Mysuru_Karnataka/maps/ndvi")
def mysuru_ndvi_map():
    if not MYSURU_NDVI_MAP.exists():
        raise HTTPException(status_code=404, detail="NDVI map not found.")

    from fastapi.responses import FileResponse

    return FileResponse(
        MYSURU_NDVI_MAP,
        media_type="image/png",
    )


@app.get("/api/v1/locations/Mysuru_Karnataka/maps/landcover")
def mysuru_landcover_map():
    if not MYSURU_LANDCOVER_MAP.exists():
        raise HTTPException(
            status_code=404,
            detail="Land-cover map not found.",
        )

    from fastapi.responses import FileResponse

    return FileResponse(
        MYSURU_LANDCOVER_MAP,
        media_type="image/png",
    )

@app.post("/api/v1/locations/analyse")
async def analyse_location_endpoint(
    location: str = Query(..., min_length=2, max_length=80),
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(2.0, gt=0, le=10),
    max_cloud_cover: float = Query(20.0, ge=0, le=100),
):
    """
    Download and analyse satellite imagery for a location.

    This operation may take several minutes.
    """

    try:
        return await analyse_location(
            location=location,
            latitude=latitude,
            longitude=longitude,
            radius_km=radius_km,
            max_cloud_cover=max_cloud_cover,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        ) from error

    except httpx.HTTPError as error:
        raise HTTPException(
            status_code=502,
            detail=f"Satellite data request failed: {error}",
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Location analysis failed: {error}",
        ) from error

def get_location_output(location: str, filename: str) -> Path:
    """Find a generated output for a location."""

    import re

    location = re.sub(
        r"[^a-zA-Z0-9_-]+",
        "_",
        location.strip(),
    ).strip("_")[:80]

    if not location:
        raise HTTPException(
            status_code=400,
            detail="A valid location name is required.",
        )

    base_dir = (
        PROJECT_ROOT
        / "data"
        / "satellite"
        / "processed"
        / "locations"
        / location
    )

    if not base_dir.exists():
        raise HTTPException(
            status_code=404,
            detail="No processed data exists for this location.",
        )

    # Search product folders, newest first.
    product_dirs = sorted(
        [p for p in base_dir.iterdir() if p.is_dir()],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )

    for product_dir in product_dirs:
        candidate = product_dir / filename

        if candidate.is_file():
            return candidate

    raise HTTPException(
        status_code=404,
        detail=f"Map not found: {filename}",
    )


@app.get("/api/v1/locations/maps/ndvi")
def location_ndvi_map(
    location: str = Query(..., min_length=2, max_length=80),
):
    path = get_location_output(
        location,
        f"{location.lower()}_ndvi.png",
    )

    return FileResponse(path, media_type="image/png")


@app.get("/api/v1/locations/maps/landcover")
def location_landcover_map(
    location: str = Query(..., min_length=2, max_length=80),
):
    path = get_location_output(
        location,
        "landcover_prediction.png",
    )

    return FileResponse(path, media_type="image/png")

@app.get("/api/v1/satellite/search")
async def satellite_search(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(2.0, gt=0, le=50),
    max_cloud_cover: float = Query(20.0, ge=0, le=100),
    limit: int = Query(5, ge=1, le=20),
):
    try:
        return await search_sentinel2(
            latitude=latitude,
            longitude=longitude,
            radius_km=radius_km,
            max_cloud_cover=max_cloud_cover,
            limit=limit,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    except httpx.HTTPError as error:
        raise HTTPException(
            status_code=502,
            detail=f"Satellite catalogue request failed: {error}",
        ) from error

@app.get("/api/v1/geocode")
async def geocode_city(
    city: str = Query(..., min_length=2, max_length=100),
):
    """
    Convert a city name into geographic coordinates.
    """

    url = "https://nominatim.openstreetmap.org/search"

    headers = {
        "User-Agent": "UrbanGreenAI/1.0 (urban planning research prototype)"
    }

    params = {
        "q": city,
        "format": "jsonv2",
        "limit": 1,
    }

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.get(
                url,
                params=params,
                headers=headers,
            )
            response.raise_for_status()
            results = response.json()

    except httpx.HTTPError as error:
        raise HTTPException(
            status_code=502,
            detail="Unable to contact the city geocoding service.",
        ) from error

    if not results:
        raise HTTPException(
            status_code=404,
            detail=f"No matching location found for '{city}'.",
        )

    result = results[0]

    return {
        "search_query": city,
        "display_name": result["display_name"],
        "latitude": float(result["lat"]),
        "longitude": float(result["lon"]),
        "source": "OpenStreetMap Nominatim",
    }