import { useEffect, useState } from "react";
import UrbanMap from "../components/UrbanMap";

const API_BASE = "http://127.0.0.1:8000";

export default function ExploreMap() {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
  const controller = new AbortController();

  async function loadStats() {
    try {
      setLoading(true);
      setError("");

      const saved = localStorage.getItem("urbangreen_latest_analysis");

      if (!saved) {
        throw new Error(
          "No location has been analysed yet. Analyse a city in Green Spaces first."
        );
      }

      const analysis = JSON.parse(saved);

      if (!analysis.study_area || !analysis.land_cover) {
        throw new Error(
          "Land-cover statistics are unavailable. Please analyse the city again."
        );
      }

      if (controller.signal.aborted) return;

      setStats({
        study_area: analysis.study_area,
        display_name: analysis.display_name || analysis.city_name,
        land_cover: analysis.land_cover,
      });
    } catch (err) {
      if (err.name !== "AbortError") {
        setError(
          err.message || "Unable to load land-cover statistics."
        );
      }
    } finally {
      if (!controller.signal.aborted) {
        setLoading(false);
      }
    }
  }

  loadStats();

  return () => controller.abort();
}, []);

  const classes = [
    {
      key: "vegetation",
      label: "Vegetation",
      color: "#239b56",
    },
    {
      key: "built_up",
      label: "Built-up",
      color: "#d73027",
    },
    {
      key: "water",
      label: "Water",
      color: "#2c7fb8",
    },
    {
      key: "bare_land",
      label: "Bare land",
      color: "#d8b365",
    },
  ];

  return (
    <div className="analysis-page">
      <section className="section-heading">
        <div>
          <div className="eyebrow">GEOSPATIAL EXPLORER</div>

          <h2>Explore your urban landscape</h2>

          <p>
  Explore {stats?.display_name || "your selected location"} and inspect
  its four-band U-Net land-cover prediction.
</p>
        </div>

        <span className="pending-badge">
          <span className="status-dot" />
          Interactive map
        </span>
      </section>

      <section className="explore-map-panel">
        <UrbanMap />
      </section>

      <section className="section-heading">
        <div>
          <div className="eyebrow">LAND-COVER SUMMARY</div>

          <h2>Predicted land-cover distribution</h2>

          <p>
  Statistics calculated from the prediction raster for{" "}
  {stats?.display_name || stats?.study_area || "your selected location"}.
</p>
        </div>
      </section>

      {loading && (
        <p className="page-message">
          Loading land-cover statistics...
        </p>
      )}

      {error && (
        <div className="page-message error-message" role="alert">
          {error}
        </div>
      )}

      {stats && (
        <>
          <section className="metrics-grid">
            {classes.map((item) => {
              const result = stats.land_cover[item.key];

              return (
                <article className="metric-card" key={item.key}>
                  <div className="metric-top">
                    <span>{item.label}</span>

                    <span
                      className="legend-color"
                      style={{ backgroundColor: item.color }}
                    />
                  </div>

                  <div className="metric-value">
                    {result.percentage.toFixed(2)}%
                  </div>

                  <p>
                    {result.pixels.toLocaleString()} predicted pixels
                  </p>

                  <div className="metric-footer">
                    Preliminary model prediction
                  </div>
                </article>
              );
            })}
          </section>

          <div className="notice" role="note">
            <span>ⓘ</span>

            <p>
  These are preliminary model predictions, not independently
  verified ground measurements. Results represent the selected
  location and may require further validation.
</p>
          </div>
        </>
      )}
    </div>
  );
}