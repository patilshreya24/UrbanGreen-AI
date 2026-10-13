import { useEffect, useState } from "react";

export default function PlanningInsights() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
  try {
    const saved = localStorage.getItem(
      "urbangreen_latest_analysis"
    );

    if (!saved) {
      setError(
        "No location analysis found. Please analyse a city in Green Spaces first."
      );
      return;
    }

    const data = JSON.parse(saved);

    if (!data.land_cover) {
      setError(
        "Land-cover statistics are not available for this analysis yet."
      );
      return;
    }

    setStats(data);
    setError("");
  } catch {
    setError("Unable to load the saved location analysis.");
  } finally {
    setLoading(false);
  }
}, []);

  const vegetation = stats?.land_cover?.vegetation;
const builtUp = stats?.land_cover?.built_up;
const water = stats?.land_cover?.water;
const bareLand = stats?.land_cover?.bare_land;

const hasAllClasses = Boolean(
  vegetation && builtUp && water && bareLand
);

  const greenToBuiltRatio =
    vegetation && builtUp && builtUp.percentage > 0
      ? (vegetation.percentage / builtUp.percentage).toFixed(2)
      : null;

  const classes = [
    {
      key: "vegetation",
      label: "Vegetation",
      description: "Predicted green cover",
      color: "#239b56",
      data: vegetation,
    },
    {
      key: "built_up",
      label: "Built-up",
      description: "Predicted developed surfaces",
      color: "#d73027",
      data: builtUp,
    },
    {
      key: "water",
      label: "Water",
      description: "Predicted water coverage",
      color: "#2c7fb8",
      data: water,
    },
    {
      key: "bare_land",
      label: "Bare land",
      description: "Predicted bare land",
      color: "#d8b365",
      data: bareLand,
    },
  ];

  return (
    <div className="analysis-page">
      {/* Page heading */}
      <section className="section-heading">
        <div>
          <div className="eyebrow">URBAN PLANNING INTELLIGENCE</div>

          <h2>Planning insights</h2>

          <p>
            Explore land-cover patterns for{" "}
{stats?.display_name || stats?.study_area || "your selected location"}.
          </p>
        </div>

        <span className="pending-badge">
          <span className="status-dot" />
          Preliminary analysis
        </span>
      </section>

      {loading && (
        <div className="notice" role="status">
          Loading planning statistics...
        </div>
      )}

      {error && (
        <div className="notice error-message" role="alert">
          {error}
        </div>
      )}

      {!loading && stats && hasAllClasses && (
        <>
          {/* Main planning metrics */}
          <section className="metrics-grid">
            <article className="metric-card">
              <div className="metric-top">
                <span>Predicted green cover</span>
                <span className="metric-icon green">♧</span>
              </div>

              <div className="metric-value">
                {vegetation.percentage.toFixed(2)}%
              </div>

              <p>Area classified as vegetation</p>

              <div className="metric-footer">
                Four-band U-Net prediction
              </div>
            </article>

            <article className="metric-card">
              <div className="metric-top">
                <span>Predicted built-up area</span>
                <span className="metric-icon sand">▦</span>
              </div>

              <div className="metric-value">
                {builtUp.percentage.toFixed(2)}%
              </div>

              <p>Area classified as built-up</p>

              <div className="metric-footer">
                Four-band U-Net prediction
              </div>
            </article>

            <article className="metric-card">
              <div className="metric-top">
                <span>Green-to-built-up ratio</span>
                <span className="metric-icon green">↔</span>
              </div>

              <div className="metric-value">
                {greenToBuiltRatio ?? "—"}
              </div>

              <p>
                Predicted vegetation coverage per unit of built-up
                coverage
              </p>

              <div className="metric-footer">
                Calculated from predicted percentages
              </div>
            </article>

            <article className="metric-card">
              <div className="metric-top">
                <span>Water coverage</span>
                <span className="metric-icon blue">≈</span>
              </div>

              <div className="metric-value">
                {water.percentage.toFixed(2)}%
              </div>

              <p>Area classified as water</p>

              <div className="metric-footer">
                Four-band U-Net prediction
              </div>
            </article>
          </section>

          {/* Land-cover comparison */}
          <section className="analysis-panel">
            <div className="eyebrow">LAND-COVER DISTRIBUTION</div>

            <h2>Compare predicted land-cover classes</h2>

            <p>
              Compare the relative share of each predicted class
across the selected study area.
            </p>

            <div className="planning-bars">
              {classes.map((item) => (
                <div className="planning-bar-item" key={item.key}>
                  <div className="planning-bar-heading">
                    <span>{item.label}</span>

                    <strong>
                      {item.data.percentage.toFixed(2)}%
                    </strong>
                  </div>

                  <div
                    className="planning-bar-track"
                    role="img"
                    aria-label={`${item.label}: ${item.data.percentage.toFixed(2)} percent`}
                  >
                    <div
                      className="planning-bar-fill"
                      style={{
                        width: `${Math.min(
                          100,
                          Math.max(0, item.data.percentage)
                        )}%`,
                        backgroundColor: item.color,
                      }}
                    />
                  </div>

                  <p>{item.description}</p>
                </div>
              ))}
            </div>
          </section>

          {/* Planning observations */}
          <section className="analysis-panel">
            <div className="eyebrow">PLANNING OBSERVATIONS</div>

            <h2>What do these results suggest?</h2>

            <p>
              These observations are generated from the predicted
              land-cover statistics. They are not independent
              environmental assessments.
            </p>

            <div className="insight-list">
              <article className="insight-item">
                <span className="insight-number">01</span>

                <div>
                  <h3>Vegetation and developed surfaces</h3>

                  <p>
                    The model predicts vegetation coverage of{" "}
                    {vegetation.percentage.toFixed(2)}% and built-up
                    coverage of {builtUp.percentage.toFixed(2)}%.
                    These figures can help identify where further
                    spatial investigation may be useful.
                  </p>
                </div>
              </article>

              <article className="insight-item">
                <span className="insight-number">02</span>

                <div>
                  <h3>Water and open land</h3>

                  <p>
                    Predicted water coverage is{" "}
                    {water.percentage.toFixed(2)}%, while bare land
                    accounts for {bareLand.percentage.toFixed(2)}%.
                    These classes may warrant closer inspection using
                    higher-resolution imagery or field observations.
                  </p>
                </div>
              </article>

              <article className="insight-item">
                <span className="insight-number">03</span>

                <div>
                  <h3>Potential green-space planning</h3>

                  <p>
                    The land-cover map can be used as a starting point
                    for investigating vegetation distribution.
                    Identifying suitable park locations, however,
                    requires additional information such as land
                    ownership, population density, existing parks,
                    road access, and planning restrictions.
                  </p>
                </div>
              </article>
            </div>
          </section>

          {/* Limitations */}
          <div className="notice" role="note">
            <span>ⓘ</span>

            <p>
              <strong>Interpretation limitations:</strong> These
              figures are preliminary U-Net predictions, not
              independently verified measurements. The model was
              evaluated against WorldCover 2021 reference labels,
              whereas the Sentinel-2 imagery is from 2026. This page
              does not calculate park accessibility, population
              access, or actual planning suitability.
            </p>
          </div>
        </>
      )}
    </div>
  );
}