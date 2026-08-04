# 🌊 SuddSight

**Interpretable Flood-Risk Intelligence for the Sudd Wetland, South Sudan**

SuddSight is a full-stack, explainable machine learning system that predicts flood risk across nine flood-prone counties in the Sudd Wetland region of South Sudan. It combines real multi-source satellite data with six trained ML models and SHAP-based explainability to give humanitarian responders transparent, actionable, 14-day early-warning intelligence.

Built as a BSc Software Engineering capstone project at African Leadership University.

---

## Why This Exists

South Sudan operates roughly 12 functional river gauges for a country of 644,000 km² — leaving most of the flood-prone Sudd Wetland unmonitored. Existing early warning relies on manual field reports that arrive 5–14 days after flooding begins, by which point evacuation and preparedness windows have closed.

SuddSight addresses this by turning freely available satellite data into localized, explainable flood-risk forecasts — without requiring any new ground infrastructure.

---

## Key Features

- **Real, verified satellite data** — not synthetic: CHIRPS rainfall, MODIS NDVI, SRTM elevation, and OCHA historical flood records, all acquired and cross-validated against known events (e.g. the 2024 South Sudan floods)
- **Six trained ML models** compared head-to-head: XGBoost, Random Forest, SVM, LSTM, GRU, and an ARIMA statistical baseline
- **SHAP explainability** — every prediction shows exactly which factors drove it and by how much, in plain language
- **SuddSight Advisory** — combines model output with real upstream hydrology (Lake Victoria flood-wave transit context) for honest, non-overstated guidance
- **Interactive map dashboard** — click any county to see live risk assessment
- **Downloadable PDF situation reports** — for offline sharing with field teams
- **Live activity log** — tracks assessments made over time, not just a single snapshot

---

## Model Performance

All models evaluated with stratified 5-fold cross-validation on real satellite-derived features and real OCHA flood labels (230 samples, ~10% flood-positive class).

| Model | Accuracy | Precision | Recall | F1-Score | AUC-ROC |
|---|---|---|---|---|---|
| XGBoost | 86.1% | 42.2% | 38.0% | 37.7% | 83.3% |
| Random Forest | 79.6% | 32.7% | 55.0% | 39.5% | 83.0% |
| SVM | 71.3% | 25.5% | 83.0% | 38.6% | 82.9% |
| **LSTM** | **88.0%** | 51.2% | **92.0%** | **65.4%** | **95.8%** |
| GRU | 88.0% | 52.5% | 88.0% | 64.9% | 95.5% |
| ARIMA (baseline) | 82.4% | 50.0% | 33.3% | 40.0% | 85.7% |

LSTM and GRU substantially outperform the flat-row models, indicating that sequential/temporal structure carries real predictive signal for this task. XGBoost is used for live dashboard predictions due to its fast, exact SHAP explainability (TreeSHAP), balancing the proposal's accuracy/interpretability/efficiency selection criteria.

---

## Tech Stack

**Backend**
- Python, FastAPI, Uvicorn
- Pandas, NumPy, Scikit-learn, XGBoost, TensorFlow/Keras, statsmodels
- Rasterio, GeoPandas (geospatial processing)
- SHAP (explainability)
- SQLite (prediction logging)

**Frontend**
- React 19 + Vite
- React-Leaflet (interactive map)
- Recharts (SHAP visualization)
- jsPDF (report generation)
- Lucide React (icons)

**Data Sources**
| Source | Variable | Resolution | Provider |
|---|---|---|---|
| CHIRPS v3.0 | Rainfall | 0.05° | UC Santa Barbara |
| MODIS MOD13Q1.061 | NDVI (vegetation) | 250m, 16-day | NASA AppEEARS |
| SRTM GL1 | Elevation | 30m | NASA JPL / OpenTopography |
| OCHA | Historical flood events | County-level | UN Humanitarian Data Exchange |

---

## Project Structure

suddsight/
├── backend/
│   ├── src/
│   │   ├── download_chirps.py       # CHIRPS rainfall acquisition
│   │   ├── download_modis_bundle.py # MODIS NDVI acquisition
│   │   ├── download_srtm.py         # SRTM elevation acquisition
│   │   ├── parse_ocha.py            # OCHA flood event parsing
│   │   ├── build_features_v2.py     # Feature engineering (lagged NDVI, cumulative rainfall, flood-history distance)
│   │   ├── merge_final_dataset.py   # Final training dataset assembly
│   │   ├── train_xgboost.py         # Model training (x6, one per architecture)
│   │   ├── train_lstm.py
│   │   ├── train_gru.py
│   │   ├── train_random_forest.py
│   │   ├── train_svm.py
│   │   ├── train_arima.py
│   │   ├── shap_xgboost.py          # SHAP explainability
│   │   └── api.py                   # FastAPI backend
│   ├── models/                      # Trained model artifacts
│   └── data/processed/              # Cleaned datasets
├── frontend/
│   └── src/
│       ├── App.jsx                  # Main dashboard
│       └── api.js                   # Backend API client
└── README.md

---

## Running Locally

**Backend:**
```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
python -m uvicorn src.api:app --reload --port 8000
```

**Frontend** (in a separate terminal):
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. The FastAPI backend must be running on port 8000 for the dashboard to fetch predictions.

---

## Honest Limitations

In the interest of transparency (consistent with this project's own explainability principles):

- **Sample size**: trained on 2 years of real data (2023–2024, 230 samples) rather than the originally scoped 15-year, 129,600-sample dataset, due to capstone time constraints. This is a deliberate, documented scope reduction — not a hidden shortcut.
- **Class imbalance**: only ~10% of samples are real flood-positive cases, limiting recall on some models. Reported honestly rather than obscured behind accuracy alone.
- **County-month resolution**: predictions operate at monthly, county-level granularity rather than daily grid-cell resolution — a pragmatic trade-off given real data acquisition constraints within the project timeline.

Every model result in this repository reflects real satellite data and real historical flood records — no synthetic data was used in the reported models.

---

## Author

**Daniel Marial Reng Kudum**
BSc Software Engineering, African Leadership University
Supervisor: Hubert Apana

---

## Responsible Use

SuddSight is a decision-support tool, not a replacement for expert judgment. Predictions carry uncertainty. Final evacuation and disaster response decisions remain under the authority of the Relief and Rehabilitation Commission and humanitarian partners. 

## Authentication
`/predict` and `/history` require HTTP Basic Auth.
Default credentials for review purposes: username `reviewer`, password `suddsight2026`.
Set `SUDDSIGHT_USER` and `SUDDSIGHT_PASS` environment variables to override before any production use.

