"""
api.py
SuddSight - FastAPI backend for the flood-risk prediction dashboard.
Serves predictions from the deployed XGBoost model with SHAP explanations,
and logs each prediction to a local SQLite database.
"""

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel
import pandas as pd
import numpy as np
import pickle
import shap
import sqlite3
import os
import secrets
from datetime import datetime

app = FastAPI(title="SuddSight API", description="Interpretable Flood-Risk Prediction for the Sudd Wetland")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Load model and SHAP explainer once at startup ---
with open("models/xgboost_model.pkl", "rb") as f:
    model = pickle.load(f)
with open("models/xgboost_features.pkl", "rb") as f:
    FEATURES = pickle.load(f)

explainer = shap.TreeExplainer(model)

# --- Basic authentication (added per defense panel feedback) ---
security = HTTPBasic()
API_USERNAME = os.environ.get("SUDDSIGHT_USER", "reviewer")
API_PASSWORD = os.environ.get("SUDDSIGHT_PASS", "suddsight2026")

def verify_credentials(credentials: HTTPBasicCredentials = Depends(security)):
    correct_username = secrets.compare_digest(credentials.username, API_USERNAME)
    correct_password = secrets.compare_digest(credentials.password, API_PASSWORD)
    if not (correct_username and correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username

# --- Set up SQLite log ---
DB_PATH = "data/processed/suddsight_predictions.db"

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            county TEXT,
            rainfall_mm REAL,
            rainfall_60d_cumulative REAL,
            ndvi_lag1 REAL,
            elevation_m REAL,
            dist_to_flood_history_km REAL,
            wet_season INTEGER,
            flood_probability REAL,
            flood_prediction INTEGER
        )
    """)
    conn.commit()
    conn.close()

init_db()

class PredictionRequest(BaseModel):
    county: str = "Bor South"
    rainfall_mm: float
    rainfall_60d_cumulative: float
    ndvi_lag1: float
    elevation_m: float
    dist_to_flood_history_km: float
    wet_season: int

@app.get("/")
def root():
    return {"message": "SuddSight API - Interpretable Flood-Risk Prediction for the Sudd Wetland"}

@app.post("/predict")
def predict(req: PredictionRequest, user: str = Depends(verify_credentials)):
    input_df = pd.DataFrame([{
        "rainfall_mm": req.rainfall_mm,
        "rainfall_60d_cumulative": req.rainfall_60d_cumulative,
        "ndvi_lag1": req.ndvi_lag1,
        "elevation_m": req.elevation_m,
        "dist_to_flood_history_km": req.dist_to_flood_history_km,
        "wet_season": req.wet_season
    }])[FEATURES]

    proba = float(model.predict_proba(input_df)[0][1])
    prediction = int(proba > 0.5)

    shap_values = explainer.shap_values(input_df)[0]
    explanation = []
    for feat, val, shap_val in zip(FEATURES, input_df.iloc[0], shap_values):
        explanation.append({
            "feature": feat,
            "value": float(val),
            "impact": float(shap_val),
            "direction": "increases" if shap_val > 0 else "decreases"
        })
    explanation.sort(key=lambda x: abs(x["impact"]), reverse=True)

    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO predictions (timestamp, county, rainfall_mm, rainfall_60d_cumulative, ndvi_lag1, elevation_m, dist_to_flood_history_km, wet_season, flood_probability, flood_prediction) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (datetime.now().isoformat(), req.county, req.rainfall_mm, req.rainfall_60d_cumulative, req.ndvi_lag1, req.elevation_m, req.dist_to_flood_history_km, req.wet_season, proba, prediction)
    )
    conn.commit()
    conn.close()

    return {
        "county": req.county,
        "flood_probability": round(proba, 4),
        "flood_prediction": prediction,
        "risk_level": "HIGH" if proba > 0.6 else "MEDIUM" if proba > 0.3 else "LOW",
        "explanation": explanation
    }

@app.get("/history")
def get_history(limit: int = 20, user: str = Depends(verify_credentials)):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM predictions ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    conn.close()
    return [dict(row) for row in rows]

@app.get("/counties")
def get_counties():
    df = pd.read_csv("data/processed/final_training_dataset_v2_no_nan.csv")
    latest = df.sort_values(["year", "month"]).groupby("county").last().reset_index()
    return latest[["county", "state", "rainfall_mm", "rainfall_60d_cumulative", "ndvi_lag1", "elevation_m", "dist_to_flood_history_km", "wet_season"]].to_dict(orient="records")
