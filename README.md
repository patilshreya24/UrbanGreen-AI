# 🌱 UrbanGreen AI

### Deep Learning for Sustainable Urban Planning

**An AI-powered geospatial intelligence platform for analysing urban environments using satellite imagery, deep learning and remote sensing.**

UrbanGreen AI is designed to transform satellite imagery and geographical data into meaningful environmental insights that can support sustainable urban planning.

The platform combines deep learning, satellite image processing and geospatial analytics to study urban expansion, green-space accessibility, land surface temperature and potential flood susceptibility.

---

## 🌍 Project Overview

Urbanisation is continuously transforming cities. Increasing built-up areas, declining vegetation, unequal access to green spaces, urban heat and flood susceptibility create significant environmental challenges.

UrbanGreen AI brings multiple geospatial analytical capabilities together in a unified web application.

The platform provides interactive visualisations, geographical maps and analytical statistics to help users understand urban environmental conditions.

## ✨ Key Features

### 🛰️ 1. Historical Land-Cover Change Detection

Analyse changes in land cover across different time periods using satellite imagery and deep learning.

Features:
- Satellite image comparison.
- Pixel-level land-cover classification.
- Vegetation change analysis.
- Built-up area expansion analysis.
- Water-body and bare-land change analysis.
- Land-cover transition statistics.

### 🌳 2. Green-Space Accessibility Analysis

Evaluate the geographical accessibility of urban parks and green spaces.

Features:
- Park and green-space data retrieval using OpenStreetMap.
- Geospatial accessibility analysis.
- Accessibility classification.
- Green-space statistics.
- Interactive accessibility visualisation.

### 🌡️ 3. Urban Heat Analysis

Estimate Land Surface Temperature using Landsat thermal satellite imagery.

Features:
- Landsat thermal-band processing.
- Cloud masking.
- Land Surface Temperature estimation.
- Temperature distribution analysis.
- Temperature statistics and visualisation.

### 🌊 4. Flood Susceptibility Analysis

Identify areas with relatively higher potential susceptibility to flooding using geographical and environmental factors.

Factors considered:
- Elevation.
- Terrain slope.
- Proximity to water bodies.
- Land-cover characteristics.

Features:
- Geospatial factor analysis.
- Weighted susceptibility scoring.
- Susceptibility classification.
- Flood susceptibility map generation.
- Statistical summaries.

**Note:** Flood susceptibility is a preliminary analytical assessment. It is not a real-time flood prediction or warning system.

### 🗺️ 5. Interactive Map Exploration

Explore geographical information and analytical outputs through an interactive mapping interface.

### 📊 6. Planning Insights

Present environmental analysis results in a form that can support urban planning and sustainability discussions.

---

## 🧠 Deep Learning Architecture

UrbanGreen AI incorporates a U-Net-based semantic segmentation model for satellite land-cover classification.

U-Net is a convolutional neural network architecture designed for pixel-level image segmentation.

### Satellite Input Bands

The model uses four Sentinel-2 spectral bands:

| Band | Description |
|---|---|
| B02 | Blue |
| B03 | Green |
| B04 | Red |
| B08 | Near Infrared |

### Land-Cover Categories

The classification pipeline focuses on four major categories:

- Vegetation
- Built-up areas
- Water bodies
- Bare land

### Machine Learning Pipeline

The machine learning workflow includes:

1. Satellite dataset acquisition.
2. Image preprocessing.
3. Label preparation.
4. Dataset preparation.
5. U-Net model training.
6. Model evaluation.
7. Land-cover prediction.
8. Map generation and visualisation.

### Machine Learning Scripts

Located in `backend/ml/`:

| File | Purpose |
|---|---|
| `train_unet.py` | U-Net model training |
| `evaluate_unet.py` | Model evaluation |
| `predict_landcover.py` | Land-cover prediction |
| `prepare_dataset.py` | Dataset preparation |
| `prepare_labels.py` | Training label preparation |
| `create_map_overlay.py` | Map visualisation and overlays |

---

## 🛰️ Satellite Data and Geospatial Sources

| Data Source | Application |
|---|---|
| Sentinel-2 | Multispectral land-cover analysis |
| Landsat 8/9 | Thermal analysis |
| ESA WorldCover | Land-cover reference labels |
| OpenStreetMap | Park and green-space information |
| Digital Elevation Model (DEM) | Terrain and elevation analysis |

Satellite data acquisition utilities are maintained in the backend.

These include scripts for Copernicus Data Space Ecosystem (CDSE) authentication and satellite-band downloads.

---

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Frontend | React, JavaScript, Vite |
| Backend | Python, FastAPI |
| Deep Learning | PyTorch, U-Net |
| Image Processing | NumPy, Rasterio |
| Geospatial Analysis | GeoPandas, SciPy |
| Satellite Imagery | Sentinel-2, Landsat |
| Geographical Data | OpenStreetMap |
| Visualisation | Matplotlib |
| Development | VS Code |
| Version Control | Git, GitHub |

---

## 🏗️ System Architecture

```text
             SATELLITE & GEO DATA
                      |
       Sentinel-2 / Landsat / DEM / OSM
                      |
                      v
              DATA ACQUISITION
                      |
             Image Preprocessing
                      |
                      v
             GEOSPATIAL PROCESSING
                      |
          +-----------+-----------+
          |           |           |
          v           v           v
       U-Net       Thermal     Terrain &
    Classification Processing  Spatial Analysis
          |           |           |
          +-----------+-----------+
                      |
                      v
               ANALYTICAL RESULTS
                      |
                      v
                FASTAPI BACKEND
                      |
                 REST APIs
                      |
                      v
                REACT FRONTEND
                      |
                      v
              URBANGREEN AI DASHBOARD
```

---

## 📂 Project Structure

```text
UrbanGreen-AI/
│
├── backend/
│   ├── app/
│   │   └── main.py
│   │
│   ├── geospatial/
│   │   ├── accessibility.py
│   │   ├── accessibility_statistics.py
│   │   ├── crop_location_bands.py
│   │   ├── flood_susceptibility.py
│   │   ├── landsat_thermal.py
│   │   ├── location_pipeline.py
│   │   └── park_data.py
│   │
│   ├── ml/
│   │   ├── train_unet.py
│   │   ├── evaluate_unet.py
│   │   ├── predict_landcover.py
│   │   ├── prepare_dataset.py
│   │   └── prepare_labels.py
│   │
│   ├── cdse_auth.py
│   ├── cdse_download.py
│   ├── download_bands.py
│   └── test_cdse_auth.py
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── assets/
│   │   ├── components/
│   │   ├── pages/
│   │   │   ├── ChangeAnalysis.jsx
│   │   │   ├── ExploreMap.jsx
│   │   │   ├── FloodSusceptibility.jsx
│   │   │   ├── GreenSpaces.jsx
│   │   │   ├── PlanningInsights.jsx
│   │   │   └── UrbanHeat.jsx
│   │   │
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   │
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.js
│
├── data/
├── test_flood.py
├── .gitignore
└── README.md
```

*The structure above highlights the principal files. Additional scripts, configuration files and generated data may exist.*

---

## ⚙️ Installation and Setup

### Prerequisites

- Python
- Node.js
- npm
- Git

### 1. Clone the repository

```bash
git clone https://github.com/patilshreya24/UrbanGreen-AI.git

cd UrbanGreen-AI
```

### 2. Create a Python virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install backend dependencies

Install the Python packages required by the project.

The complete dependency list should be maintained in a backend requirements file.

### 4. Configure environment variables

Create a local `.env` file for the credentials and configuration required by the satellite data acquisition pipeline.

Never commit API credentials, passwords or access tokens.

### 5. Start the backend

From the project root:

```bash
uvicorn backend.app.main:app --reload
```

Backend:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### 6. Start the frontend

Open another terminal:

```bash
cd frontend

npm install

npm run dev
```

Frontend:

`http://localhost:5173`

---

## 📊 Study Areas

The project has previously been tested using geographical study areas including:

- Yelahanka, Bengaluru, Karnataka.
- Mysuru, Karnataka.

The availability of results depends on the configured geographical area and the satellite and geospatial datasets available for processing.

---

## 🌱 Applications

UrbanGreen AI aims to support:

- Sustainable urban development.
- Urban expansion monitoring.
- Vegetation and land-cover monitoring.
- Green-space planning.
- Urban heat assessment.
- Preliminary flood susceptibility assessment.
- Environmental monitoring.
- Data-driven geographical planning.

---

## ⚠️ Limitations

- Land-cover classification performance depends on training data and model generalisation.
- Predictions outside the training region require independent validation.
- Land Surface Temperature is different from atmospheric air temperature.
- Flood susceptibility scores are preliminary indicators, not validated flood forecasts.
- Satellite imagery quality, cloud cover and data availability can affect analysis.
- Geospatial outputs depend on correct coordinate reference systems and spatial alignment.

---

## 🚀 Future Enhancements

- Integration with PostgreSQL and PostGIS.
- Improved deep-learning model validation.
- Expanded geographical coverage.
- Advanced flood-risk modelling.
- Automated satellite data acquisition.
- Historical environmental trend analysis.
- Improved interactive geospatial visualisations.
- Cloud deployment and scalable processing.

---

## 👩‍💻 Author

**Shreya Patil**

GitHub: [patilshreya24](https://github.com/patilshreya24)

---

## 📄 License

No open-source license has been specified yet. All rights are reserved by the project owner unless a license is added.