import { useCallback, useEffect, useRef, useState } from "react";

const API_BASE = "http://127.0.0.1:8000";

export default function GreenSpaces({
  initialCity,
  onAnalysisComplete,
  autoAnalyse,
  onAutoAnalyseStart,
}) {
  const [city, setCity] = useState(initialCity || "Mysuru");
  const autoAnalysisStarted = useRef(false);
  const [analysis, setAnalysis] = useState(null);
  const [accessibility, setAccessibility] = useState(null);

  const [error, setError] = useState("");
  const [accessibilityError, setAccessibilityError] = useState("");
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(false);
  const [accessibilityLoading, setAccessibilityLoading] = useState(false);

  const analyseCity = useCallback(async (event, cityToAnalyse = city) => {
    event?.preventDefault();

    const cityName = cityToAnalyse.trim();

    if (cityName.length < 2) {
      setError("Please enter a valid city name.");
      return;
    }

    setLoading(true);
    setError("");
    setAccessibilityError("");
    setStatus("Finding the city's coordinates...");
    setAnalysis(null);
    setAccessibility(null);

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

      // 2. Run satellite analysis.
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

      // 3. Save satellite results.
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

      // 4. Run green-space accessibility analysis.
      setAccessibilityLoading(true);
      setStatus("Calculating green-space accessibility...");

      try {
        const accessibilityParams = new URLSearchParams({
          city_name: cityName,
          latitude: geocodeData.latitude,
          longitude: geocodeData.longitude,
          distance: "3000",
        });

        const accessibilityResponse = await fetch(
          `${API_BASE}/api/v1/green-accessibility?${accessibilityParams.toString()}`
        );

        const accessibilityData = await accessibilityResponse.json();

        if (!accessibilityResponse.ok) {
          throw new Error(
            accessibilityData.detail ||
              "Green accessibility analysis failed."
          );
        }

        setAccessibility(accessibilityData);

      } catch (accessibilityErr) {
        setAccessibilityError(
          accessibilityErr.message ||
            "Unable to calculate green accessibility."
        );
      } finally {
        setAccessibilityLoading(false);
      }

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
    
  }, [city, onAnalysisComplete]);
useEffect(() => {
  if (!autoAnalyse || autoAnalysisStarted.current) return;

  autoAnalysisStarted.current = true;
  onAutoAnalyseStart?.();
  analyseCity(undefined, initialCity || city);
}, [autoAnalyse, initialCity, onAutoAnalyseStart, city, analyseCity]);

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

  const accessibilityStats = accessibility?.statistics;

  const accessibilityClasses = accessibilityStats
    ? [
        {
          label: "High accessibility",
          data: accessibilityStats.high_accessibility,
          color: "#239b56",
        },
        {
          label: "Moderate accessibility",
          data: accessibilityStats.moderate_accessibility,
          color: "#e6a23c",
        },
        {
          label: "Low accessibility",
          data: accessibilityStats.low_accessibility,
          color: "#d9534f",
        },
      ]
    : [];

  return (
    <div className="analysis-page">

      {/* PAGE HEADER */}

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

      {/* CITY INPUT */}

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
              placeholder="Enter a city"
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
            Please keep this page open while the analysis is running.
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

      {/* SATELLITE ANALYSIS */}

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
              <p>NDVI raster generated successfully.</p>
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

            <p>Model: Four-band U-Net</p>

            <p>
              NDVI and land-cover results are preliminary. The model
              was trained using Yelahanka data and has not been
              independently validated for every region.
            </p>
          </section>
        </>
      )}

      {/* GREEN ACCESSIBILITY ANALYSIS */}

      {accessibilityLoading && (
        <section className="analysis-panel">
          <h2>Green-space accessibility</h2>

          <p>
            Analysing nearby green spaces and calculating accessibility...
          </p>
        </section>
      )}

      {accessibilityError && (
        <section className="analysis-panel">
          <h2>Green-space accessibility</h2>

          <div className="notice error-message" role="alert">
            {accessibilityError}
          </div>
        </section>
      )}

      {accessibility && accessibilityStats && (
        <>
          <section className="section-heading">
            <div>
              <div className="eyebrow">URBAN GREEN INFRASTRUCTURE</div>

              <h2>Green-space accessibility</h2>

              <p>
                Understand how accessible green spaces are across{" "}
                {accessibility.city}.
              </p>
            </div>

            <span className="pending-badge">
              3 km accessibility analysis
            </span>
          </section>

          {/* ACCESSIBILITY SUMMARY CARDS */}

          <section
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(190px, 1fr))",
              gap: "16px",
              marginBottom: "24px",
            }}
          >
            <div className="analysis-panel">
              <div className="eyebrow">TOTAL LOCATIONS</div>

              <h2>
                {accessibilityStats.total_locations?.toLocaleString("en-IN")}
              </h2>

              <p>Locations analysed</p>
            </div>

            <div className="analysis-panel">
              <div className="eyebrow">GREEN SPACES</div>

              <h2>
                {accessibilityStats.total_green_spaces?.toLocaleString("en-IN")}
              </h2>

              <p>Identified green spaces</p>
            </div>

            <div className="analysis-panel">
              <div className="eyebrow">HIGH ACCESSIBILITY</div>

              <h2>
                {accessibilityStats.high_accessibility?.percentage}%
              </h2>

              <p>Locations with high accessibility</p>
            </div>
          </section>

          {/* ACCESSIBILITY DISTRIBUTION */}

          <section className="analysis-panel">
            <div className="eyebrow">ACCESSIBILITY DISTRIBUTION</div>

            <h2>How accessible are green spaces?</h2>

            <p>
              Distribution of analysed locations by green-space
              accessibility level.
            </p>

            <div style={{ marginTop: "28px" }}>
              {accessibilityClasses.map((item) => (
                <div key={item.label} style={{ marginBottom: "26px" }}>
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      gap: "12px",
                      marginBottom: "10px",
                    }}
                  >
                    <strong>{item.label}</strong>

                    <strong>
                      {item.data?.percentage}%
                    </strong>
                  </div>

                  <div
                    style={{
                      width: "100%",
                      height: "12px",
                      background: "#edf1eb",
                      borderRadius: "20px",
                      overflow: "hidden",
                    }}
                  >
                    <div
                      style={{
                        width: `${item.data?.percentage || 0}%`,
                        height: "100%",
                        background: item.color,
                        borderRadius: "20px",
                        transition: "width 0.5s ease",
                      }}
                    />
                  </div>

                  <p
                    style={{
                      marginTop: "8px",
                      fontSize: "13px",
                      color: "#718078",
                    }}
                  >
                    {item.data?.count?.toLocaleString("en-IN")} locations
                  </p>
                </div>
              ))}
            </div>
          </section>

          {/* PLANNING OBSERVATIONS */}

          <section className="analysis-panel">
            <div className="eyebrow">PLANNING OBSERVATIONS</div>

            <h2>What do these results suggest?</h2>

            <p>
              These statistics provide an initial indication of
              differences in green-space accessibility across the
              analysed area.
            </p>

            {accessibilityStats.low_accessibility?.percentage > 0 && (
              <div style={{ marginTop: "20px" }}>
                <h3>Areas requiring attention</h3>

                <p>
                  {accessibilityStats.low_accessibility.percentage}% of
                  analysed locations fall into the low-accessibility
                  category. These areas may deserve further investigation
                  when planning new parks and green infrastructure.
                </p>
              </div>
            )}

            <p
              style={{
                marginTop: "20px",
                fontSize: "13px",
                color: "#718078",
              }}
            >
              These are preliminary accessibility statistics, not a
              direct measurement of walking routes or individual
              residents' access to parks.
            </p>
          </section>
        </>
      )}
    </div>
  );
}