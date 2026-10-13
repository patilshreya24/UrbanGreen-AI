import { useState } from "react";

const API_BASE = "http://127.0.0.1:8000";

export default function GreenSpaces({ initialCity, onAnalysisComplete }) {
  const [city, setCity] = useState(initialCity || "Mysuru");
  const [analysis, setAnalysis] = useState(null);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(false);

  async function analyseCity(event) {
    event.preventDefault();

    const cityName = city.trim();

    if (cityName.length < 2) {
      setError("Please enter a valid city name.");
      return;
    }

    setLoading(true);
    setError("");
    setStatus("Finding the city's coordinates...");
    setAnalysis(null);

    try {
      // 1. Find city coordinates.
      const geocodeResponse = await fetch(
        `${API_BASE}/api/v1/geocode?city=${encodeURIComponent(cityName)}`
      );

      const geocodeData = await geocodeResponse.json();

      if (!geocodeResponse.ok) {
        throw new Error(
          geocodeData.detail || "Unable to find this city."
        );
      }

      setStatus(
        `Found ${geocodeData.display_name}. Searching for satellite imagery...`
      );

      // 2. Start the satellite-analysis pipeline.
      const params = new URLSearchParams({
        location: cityName,
        latitude: geocodeData.latitude,
        longitude: geocodeData.longitude,
        radius_km: "2",
        max_cloud_cover: "20",
      });

      setStatus(
        "Processing satellite imagery. This may take several minutes..."
      );

      const analysisResponse = await fetch(
        `${API_BASE}/api/v1/locations/analyse?${params.toString()}`,
        {
          method: "POST",
        }
      );

      const analysisData = await analysisResponse.json();

      if (!analysisResponse.ok) {
        throw new Error(
          analysisData.detail || "Satellite analysis failed."
        );
      }

      // 3. Save results for display.
      const completedAnalysis = {
  ...analysisData,
  display_name: geocodeData.display_name,
  city_name: cityName,
  latitude: geocodeData.latitude,
  longitude: geocodeData.longitude,
  ndvi: analysisData.ndvi ?? null,
  land_cover: analysisData.land_cover ?? null,
};

setAnalysis(completedAnalysis);

localStorage.setItem(
  "urbangreen_latest_analysis",
  JSON.stringify(completedAnalysis)
);

onAnalysisComplete?.();

      setStatus("Analysis completed successfully.");
    } catch (err) {
      setError(
        err.message ||
          "Something went wrong while analysing this location."
      );
      setStatus("");
    } finally {
      setLoading(false);
    }
  }

  const outputLocation = analysis?.study_area;

  const locationQuery = outputLocation
    ? `location=${encodeURIComponent(outputLocation)}`
    : "";

  const ndviMapUrl = analysis
    ? `${API_BASE}/api/v1/locations/maps/ndvi?${locationQuery}&v=${encodeURIComponent(
        analysis.satellite_product
      )}`
    : "";

  const landcoverMapUrl = analysis
    ? `${API_BASE}/api/v1/locations/maps/landcover?${locationQuery}&v=${encodeURIComponent(
        analysis.satellite_product
      )}`
    : "";

  return (
    <div className="analysis-page">
      <section className="section-heading">
        <div>
          <div className="eyebrow">VEGETATION INTELLIGENCE</div>
          <h2>Understand your city's green cover</h2>
          <p>
            Explore vegetation and predicted land cover using
            Sentinel-2 satellite imagery.
          </p>
        </div>

        <span className="pending-badge">
          <span className="status-dot" />
          Preliminary analysis
        </span>
      </section>

      <section className="analysis-panel">
        <h2>Analyse a city</h2>

        <form onSubmit={analyseCity}>
          <label htmlFor="city-name">City name</label>

          <div
            style={{
              display: "flex",
              gap: "12px",
              flexWrap: "wrap",
              marginTop: "8px",
            }}
          >
            <input
              id="city-name"
              type="text"
              value={city}
              onChange={(event) => setCity(event.target.value)}
              placeholder="Enter a city, e.g. London"
              required
              minLength={2}
              maxLength={100}
              disabled={loading}
              style={{
                flex: "1 1 240px",
                padding: "12px",
                border: "1px solid #ccc",
                borderRadius: "8px",
                fontSize: "15px",
              }}
            />

            <button
              type="submit"
              disabled={loading}
              style={{
                padding: "12px 20px",
                border: "none",
                borderRadius: "8px",
                cursor: loading ? "wait" : "pointer",
                fontWeight: 600,
              }}
            >
              {loading ? "Analysing..." : "Analyse Location"}
            </button>
          </div>
        </form>

        {status && (
          <div className="notice" role="status" style={{ marginTop: "16px" }}>
            {status}
          </div>
        )}

        {loading && (
          <p>
            Please keep this page open while satellite imagery is processed.
          </p>
        )}

        {error && (
          <div
            className="notice error-message"
            role="alert"
            style={{ marginTop: "16px" }}
          >
            {error}
          </div>
        )}
      </section>

      {analysis && (
        <>
          <section className="analysis-panel">
            <div className="eyebrow">SELECTED STUDY AREA</div>

            <h2>{analysis.display_name}</h2>

            <p>
              Latitude: {analysis.coordinates.latitude.toFixed(5)}
              {" · "}
              Longitude: {analysis.coordinates.longitude.toFixed(5)}
            </p>

            <p>
              Satellite acquisition:{" "}
              {analysis.acquisition_datetime
                ? new Date(
                    analysis.acquisition_datetime
                  ).toLocaleString()
                : "Not available"}
            </p>

            <p>
              Cloud cover:{" "}
              {analysis.cloud_cover_percent != null
                ? `${Number(analysis.cloud_cover_percent).toFixed(2)}%`
                : "Not available"}
            </p>

            <span className="pending-badge">
              Preliminary model results — not independently validated
            </span>
          </section>

          <section className="analysis-panel">
            <div className="eyebrow">SATELLITE VEGETATION INDEX</div>
            <h2>NDVI map</h2>

            <p>
              NDVI uses red and near-infrared reflectance to estimate
              vegetation greenness.
            </p>

            <div className="ndvi-image-container">
              <img
                key={ndviMapUrl}
                src={ndviMapUrl}
                alt={`NDVI map for ${analysis.display_name}`}
                className="ndvi-image"
                style={{ width: "100%", height: "auto" }}
              />
            </div>

            {analysis.outputs && (
              <p>
                NDVI raster generated successfully.
              </p>
            )}
          </section>

          <section className="analysis-panel">
            <div className="eyebrow">DEEP LEARNING CLASSIFICATION</div>
            <h2>Predicted land cover</h2>

            <p>
              This map shows the land-cover classes predicted by the
              four-band U-Net model.
            </p>

            <div className="ndvi-image-container">
              <img
                key={landcoverMapUrl}
                src={landcoverMapUrl}
                alt={`Predicted land-cover map for ${analysis.display_name}`}
                className="ndvi-image"
                style={{ width: "100%", height: "auto" }}
              />
            </div>
          </section>

          <section className="analysis-panel">
            <h2>Analysis summary</h2>

            <p>
              Study area: approximately {analysis.radius_km * 2} km ×{" "}
              {analysis.radius_km * 2} km.
            </p>

            <p>
              Satellite product: {analysis.satellite_product}
            </p>

            <p>
              Model: Four-band U-Net
            </p>

            <p>
              NDVI and land-cover results are preliminary. The model
              was trained using Yelahanka data and has not been
              independently validated for every region.
            </p>
          </section>
        </>
      )}
    </div>
  );
}