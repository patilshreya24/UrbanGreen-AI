import { useEffect, useState } from "react";

const CLASSES = [
  { key: "vegetation", label: "Vegetation", color: "#239b56" },
  { key: "built_up", label: "Built-up", color: "#d73027" },
  { key: "water", label: "Water", color: "#2c7fb8" },
  { key: "bare_land", label: "Bare land", color: "#d8b365" },
];

export default function ChangeAnalysis() {
  const [analysis, setAnalysis] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    function loadAnalysis() {
      try {
        const saved = localStorage.getItem(
          "urbangreen_latest_analysis"
        );

        if (!saved) {
          setAnalysis(null);
          setError(
            "No location has been analysed yet. Visit Green Spaces and analyse a city first."
          );
          return;
        }

        const data = JSON.parse(saved);

        if (!data.land_cover || !data.study_area) {
          setAnalysis(null);
          setError(
            "Land-cover statistics are unavailable. Please analyse the city again."
          );
          return;
        }

        setAnalysis(data);
        setError("");
      } catch (err) {
        setAnalysis(null);
        setError("Unable to read the saved analysis.");
      }
    }

    loadAnalysis();

    window.addEventListener("storage", loadAnalysis);

    return () => {
      window.removeEventListener("storage", loadAnalysis);
    };
  }, []);

  const landCover = analysis?.land_cover;

  const locationName =
    analysis?.display_name ||
    analysis?.city_name ||
    analysis?.study_area ||
    "your selected location";

  const totalPixels = landCover
    ? CLASSES.reduce(
        (total, item) =>
          total + (landCover[item.key]?.pixels || 0),
        0
      )
    : 0;

  return (
    <div className="analysis-page">
      <section className="section-heading">
        <div>
          <div className="eyebrow">SATELLITE CHANGE INTELLIGENCE</div>

          <h2>Understand how your city evolves</h2>

          <p>
            Explore available land-cover information and prepare for
            historical comparison in {locationName}.
          </p>
        </div>

        <span className="pending-badge">
          <span className="status-dot" />
          Exploratory comparison
        </span>
      </section>

      <section className="analysis-panel">
        <div className="eyebrow">AVAILABLE DATASETS</div>

        <h2>Satellite observation timeline</h2>

        <p>
          The analysis uses satellite imagery to generate a
          land-cover prediction. A reference dataset may also be
          available for model evaluation, depending on the study area.
        </p>

        <div className="change-timeline">
          <article className="timeline-item">
            <div className="timeline-marker reference-marker" />

            <div className="timeline-content">
              <span className="timeline-year">2021</span>

              <h3>ESA WorldCover reference map</h3>

              <p>
                The WorldCover 2021 dataset was used as a reference
                for training and diagnostic evaluation in the
                original Yelahanka study area. Its availability
                and suitability for other locations must be verified
                separately.
              </p>

              <span className="dataset-badge">
                Reference dataset
              </span>
            </div>
          </article>

          <article className="timeline-item">
            <div className="timeline-marker prediction-marker" />

            <div className="timeline-content">
              <span className="timeline-year">
                {analysis?.acquisition_date || "Latest analysed image"}
              </span>

              <h3>Sentinel-2 satellite imagery</h3>

              <p>
                Satellite imagery processed for {locationName}
                to generate the current U-Net land-cover prediction.
              </p>

              <span className="dataset-badge">
                Model prediction
              </span>
            </div>
          </article>
        </div>
      </section>

      <section className="section-heading">
        <div>
          <div className="eyebrow">CURRENT LAND COVER</div>

          <h2>Predicted land-cover distribution</h2>

          <p>
            The current model-predicted land-cover distribution
            for {locationName}.
          </p>
        </div>
      </section>

      {error && (
        <div className="notice error-message" role="alert">
          <span>ⓘ</span>
          <p>{error}</p>
        </div>
      )}

      {landCover && (
        <>
          <section className="metrics-grid">
            {CLASSES.map((item) => {
              const result = landCover[item.key];

              if (!result) return null;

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

          <section className="analysis-panel">
            <div className="eyebrow">LAND-COVER COMPOSITION</div>

            <h2>Current class distribution</h2>

            <p>
              Each bar represents the percentage of pixels assigned
              to a land-cover class in the current prediction.
            </p>

            <div className="planning-bars">
              {CLASSES.map((item) => {
                const result = landCover[item.key];

                if (!result) return null;

                return (
                  <div
                    className="planning-bar-item"
                    key={item.key}
                  >
                    <div className="planning-bar-heading">
                      <span>{item.label}</span>

                      <strong>
                        {result.percentage.toFixed(2)}%
                      </strong>
                    </div>

                    <div
                      className="planning-bar-track"
                      role="img"
                      aria-label={`${item.label}: ${result.percentage.toFixed(2)} percent`}
                    >
                      <div
                        className="planning-bar-fill"
                        style={{
                          width: `${Math.min(
                            100,
                            result.percentage
                          )}%`,
                          backgroundColor: item.color,
                        }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>

            <p className="change-total">
              {totalPixels.toLocaleString()} classified pixels
            </p>
          </section>
        </>
      )}

      <section className="analysis-panel">
        <div className="eyebrow">HISTORICAL COMPARISON</div>

        <h2>What can we compare?</h2>

        <div className="insight-list">
          <article className="insight-item">
            <span className="insight-number">01</span>

            <div>
              <h3>Vegetation patterns</h3>

              <p>
                Compare vegetation coverage across dates once
                compatible and consistently classified maps are
                available for the same location.
              </p>
            </div>
          </article>

          <article className="insight-item">
            <span className="insight-number">02</span>

            <div>
              <h3>Urban development</h3>

              <p>
                Investigate possible changes in built-up land using
                comparable imagery, matching class definitions,
                and consistent geographic coverage.
              </p>
            </div>
          </article>

          <article className="insight-item">
            <span className="insight-number">03</span>

            <div>
              <h3>Environmental monitoring</h3>

              <p>
                A validated change-detection workflow could help
                identify locations requiring closer environmental
                investigation.
              </p>
            </div>
          </article>
        </div>
      </section>

      <div className="notice" role="note">
        <span>ⓘ</span>

        <p>
          <strong>Important limitation:</strong> This page displays
          the current land-cover prediction for {locationName}.
          It does not calculate confirmed historical land-cover
          changes. The 2021 WorldCover reference data and current
          U-Net predictions may use different sources and methods,
          so differences between their class percentages cannot
          automatically be interpreted as actual environmental change.
          The U-Net model was trained using Yelahanka data, so
          predictions for other cities require independent validation.
        </p>
      </div>
    </div>
  );
}