# Crop Yield Prediction

A Django web application for exploring district-level agricultural, climate, and vegetation data and generating crop-yield forecasts with a pre-trained XGBoost model. The application presents interactive maps, a farmer-oriented prediction calculator, and an analytics dashboard for data covering Kazakhstan regions and districts.

## Project Overview

Crop Yield Prediction combines a Django backend, static browser-based interfaces, local tabular datasets, and a serialized machine-learning model. Users can explore climate and drought indicators, compare predicted and recorded yields where the dataset provides them, calculate a district-specific forecast using fertilizer inputs, and review aggregate analytics.

The repository contains data for 2000–2026. The interface is available in Kazakh, Russian, and English through its language selector and translated location-name data.

## Key Features

- Interactive climate map with weather-station points and April–August temperature, precipitation, SPI, and NDVI information.
- District- and region-level yield forecast maps, with predicted yield and recorded yield/difference shown when available.
- Farmer calculator that accepts year, region, district, cultivated area, and nitrogen/phosphorus/potassium inputs.
- Forecast summary including predicted yield, total production estimate, district-average comparison, yield/risk labels, and selected climate indicators.
- Analytics dashboard with filters for year, region, month, and metric.
- Chart-based comparisons of yield, NDVI, SPI, temperature, precipitation, district rankings, model differences, and stored factor information.
- JSON endpoints for the web interface, including climate, yield, prediction, analytics, climate-history, and GeoJSON responses.

## Technologies and Libraries

| Area | Tools used in this repository |
| --- | --- |
| Web framework | Django 5.2.13 |
| Language | Python |
| Machine learning | XGBoost 3.2.0, scikit-learn 1.6.1, joblib |
| Data processing | pandas, NumPy, openpyxl |
| Database configuration | SQLite (Django default configuration) |
| Maps | Leaflet 1.9.4 with OpenStreetMap tiles |
| Charts | Chart.js (loaded from CDN) |
| Front end | Django templates, HTML, CSS, and JavaScript |

All Python dependencies are pinned in `yield/requirements.txt`.

## Machine Learning Component

### XGBoost yield model

The application loads the pre-trained XGBoost model from `yield/main/models/xgb_yield_model.pkl` when Django imports `main.views`. Its expected input-column order is loaded from `yield/main/models/xgb_model_columns.pkl`.

The model is used to estimate district-level crop yield from the data row for a selected year, region, and district. Available model-input fields include location and year plus climate, precipitation, SPI, temperature, wind, soil, NDVI, drought/stress, and fertilizer-related variables. The repository does not include model-training code or recorded evaluation metrics, so this README does not claim a training process or model accuracy.

### Prediction workflow

1. A view loads `c2000_2026.csv` and selects records for the requested year or location.
2. Before prediction, the target columns `yield_district` and `yield_region` are removed.
3. Any expected model columns missing from the selected data are created with `NaN`, then columns are ordered to match `xgb_model_columns.pkl`.
4. `xgb_yield_model.pkl` produces predicted yield values.
5. The API returns rounded values to the browser. For years other than 2026, the yield-map endpoints also return actual yield and prediction difference when `yield_district` is present.

For the farmer calculator, the selected row is updated with the submitted nitrogen, phosphorus, potassium, and `npk_total` values before model inference. The view calculates total production as the initially predicted yield times `area_ha / 10`, then applies its implemented fertilizer adjustment rules to the displayed predicted yield.

Two JSON files provide factor data for display:

- `yield/main/models/feature_importance_by_year.json`
- `yield/main/models/feature_importance_local.json`

## Web Application Architecture

```text
Browser templates
  ├─ Climate map / Yield map (Leaflet)
  ├─ Farmer calculator (Chart.js)
  └─ Analytics dashboard (Chart.js)
            │ fetches JSON
            ▼
Django URL routes → main.views API functions
            │
            ├─ CSV / XLSX / JSON / GeoJSON data
            └─ joblib-loaded XGBoost model and column list
                        │
                        ▼
                  JSON response to browser
```

The root Django URL configuration includes the `main` application. `main/urls.py` maps pages to template-rendering views and maps API URLs to functions in `main/views.py`. The views cache CSV, Excel, translation, and local-factor reads with `lru_cache`; model artifacts are loaded once at module import.

## Main Application Functionality

| Page | Route | What it does |
| --- | --- | --- |
| Home | `/` | Introduces the application and links to its tools. |
| Climate map | `/climate/` | Displays station-based climate information and requests climate history for a selected location. |
| Yield forecast | `/yield-map/` | Switches between district and region forecast levels and displays map markers by predicted yield. |
| Farmer calculator | `/farmer/` | Requests a location/year forecast using area and NPK fertilizer inputs, then displays comparison and risk information. |
| Analytics | `/analytics/` | Filters and visualizes aggregated yield, NDVI, SPI, climate, and comparison data. |

### API endpoints

| Endpoint | Purpose |
| --- | --- |
| `/api/climate-map/` | Station-linked climate values for a selected year. |
| `/api/climate-history/` | Seasonal SPI and precipitation history for a region and district. |
| `/api/yield-map/` | District-level XGBoost predictions and available comparison fields. |
| `/api/yield-region/` | Region-level averages of district predictions and available actual values. |
| `/api/farmer-predict/` | Forecast for the farmer calculator. |
| `/api/analytics/` | Filtered dashboard metrics, rankings, chart data, and comparisons. |
| `/api/district-geojson/` | The bundled district GeoJSON FeatureCollection. |

## Maps and Geographic Visualization

The climate and yield forecast pages use Leaflet with OpenStreetMap tiles and circle markers. Both maps start centered on Kazakhstan. The climate map colors station markers by seasonal SPI level; the yield map colors markers by predicted yield. The repository also includes `yield/main/static/main/geo/kz_districts.geojson`, a GeoJSON `FeatureCollection` with 174 features and district-related properties. Django exposes this file through `/api/district-geojson/`.

## Data and Datasets

| File | Role in the application |
| --- | --- |
| `yield/main/data/c2000_2026.csv` | Primary dataset used for yield maps, farmer predictions, and analytics. It contains 3,770 records across 12 regions, 163 districts, and years 2000–2026. |
| `yield/main/data/station_to_district_mapping.csv` | Maps weather stations and coordinates to regions and districts for the climate map. |
| `yield/main/data/FINAL_DATASET_WITH_SOIL.xlsx` | Supplementary climate/soil dataset read by climate-related views; the code uses entries for two specified south-western regions. |
| `yield/main/data/name_translations.json` | Region, district, and station names in Kazakh, Russian, and English. |
| `yield/main/static/main/geo/kz_districts.geojson` | District boundary/geographic feature data served by the GeoJSON endpoint. |

The primary CSV includes geographic coordinates; monthly and seasonal precipitation, temperature, wind, soil, SPI, NDVI, stress, soil-property, fertilizer, and yield fields. The code treats `yield_district` and `yield_region` as target/comparison columns rather than model inputs.

## Project Structure

```text
.
├── README.md
└── yield/
    ├── manage.py
    ├── requirements.txt
    ├── yield/                         # Django project settings and WSGI/ASGI entry points
    └── main/                          # Django application
        ├── data/                      # CSV, XLSX, and translation data
        ├── models/                    # Serialized XGBoost artifacts and factor JSON files
        ├── static/main/
        │   ├── geo/                   # Kazakhstan district GeoJSON
        │   └── js/                    # Client-side language script
        ├── templates/main/             # Home, climate, map, farmer, and analytics pages
        ├── urls.py                     # Page and API routes
        └── views.py                    # Data loading, prediction, and JSON responses
```

## Installation

Prerequisite: install Python, then run the following from the repository root.

```bash
cd yield
python -m venv venv
```

Activate the virtual environment:

```bash
# Windows PowerShell
.\venv\Scripts\Activate.ps1

# macOS/Linux
source venv/bin/activate
```

Install the pinned packages:

```bash
pip install -r requirements.txt
```

## Run Locally

From the `yield` directory, start Django’s development server:

```bash
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in a browser.

The committed Django settings use `DEBUG = True`, an empty `ALLOWED_HOSTS` list, and SQLite defaults. They are suitable for local development; production deployment configuration is not included in this repository.

## Example Usage

1. Open the **Yield Forecast** page at `/yield-map/`.
2. Select a year and choose district or region forecast level.
3. Click a map marker to view predicted yield, climate indicators, stored factors, and—where available—actual yield with the prediction difference.
4. Open the **Farmer Calculator** at `/farmer/`.
5. Choose a supported year, region, and district; enter area in hectares and nitrogen, phosphorus, and potassium values; then select the forecast button.
6. Review the predicted yield, calculated total tons, district-average comparison, seasonal indicators, and risk label.

## Screenshots

| View | Placeholder |
| --- | --- |
| Home |![alt text](image.png) ![alt text](image-1.png) ![alt text](image-2.png)
| Climate map | ![alt text](image-3.png) ![alt text](image-4.png) ![alt text](image-5.png)
| Yield forecast map | ![alt text](image-6.png) ![alt text](image-7.png)
| Farmer calculator | ![alt text](image-8.png) ![alt text](image-9.png) ![alt text](image-10.png)
| Analytics dashboard ![alt text](image-11.png) ![alt text](image-12.png) ![alt text](image-13.png)

## Future Improvements

The following are potential next steps, not currently implemented features:

- Add reproducible training and evaluation scripts for the bundled model.
- Document data sources, collection methods, units, and preprocessing steps.
- Add automated tests for API responses, data handling, and prediction behavior.
- Add production-ready settings for secrets, allowed hosts, static-file serving, and deployment.
- Store user-submitted scenarios or forecasts if persistence is needed.
- Add screenshots and an explicit license file.

## Author

**inzhu12345** — identified from the latest Git commit metadata in this repository.
