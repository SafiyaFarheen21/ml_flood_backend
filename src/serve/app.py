import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import math
import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, File, HTTPException, Header, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

from src.generation.generate_dataset import main as generate_dataset_main
from src.models.train import main as train_main
from src.utils.model_registry import (
    get_latest_model_metadata,
    load_latest_models,
)
from src.realtime.open_meteo_client import fetch_hourly_precip, OpenMeteoError
from src.realtime.features import rainfall_to_features
from src.realtime.static_features import lookup_static_features, lookup_static_features_batch
from src.models.hybrid_models import HybridFloodPredictor

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Flood ML Backend", version="0.3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}

@app.options("/{path:path}")
async def options_handler(path: str):
    return {"status": "ok"}

# API Keys
API_KEY_NORMAL = "dev-test-key"
API_KEY_ADMIN = "dev-admin-key"

security = HTTPBearer()

def verify_api_key(api_key: Optional[str] = None, require_admin: bool = False) -> bool:
    if api_key is None:
        raise HTTPException(status_code=401, detail="Missing X-API-KEY header")
    if require_admin:
        if api_key != API_KEY_ADMIN:
            raise HTTPException(status_code=403, detail="Admin key required")
    else:
        if api_key not in [API_KEY_NORMAL, API_KEY_ADMIN]:
            raise HTTPException(status_code=403, detail="Invalid API key")
    return True

class PointFeatures(BaseModel):
    features: List[float]

class GridFeatures(BaseModel):
    points: List[List[float]]

class PredictUploadRequest(BaseModel):
    path: str

# Global Predictor Cache
_PREDICTOR_CACHE: Optional[HybridFloodPredictor] = None

def get_predictor() -> HybridFloodPredictor:
    """Get or load the cached HybridFloodPredictor."""
    global _PREDICTOR_CACHE
    if _PREDICTOR_CACHE is not None:
        return _PREDICTOR_CACHE
    
    try:
        scaler, reg, clf, metadata = load_latest_models()
        obj = joblib.load("artifacts/scaler.joblib")
        sarima = obj.get("sarima")
        lstm = obj.get("lstm")
        
        _PREDICTOR_CACHE = HybridFloodPredictor(sarima, lstm, reg, clf, scaler=scaler)
        logger.info("HybridFloodPredictor cached successfully.")
        return _PREDICTOR_CACHE
    except Exception as e:
        logger.error(f"Failed to load HybridFloodPredictor: {e}")
        raise HTTPException(status_code=500, detail=f"Model loading failed: {str(e)}")

def _load_models():
    """Fallback for single model loading if needed."""
    try:
        scaler, reg, clf, metadata = load_latest_models()
        return scaler, reg, clf
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Models not found.")

def _calculate_risk_score(depth: float, prob: float, max_depth_ref: float = 2.0) -> float:
    norm_depth = min(max(depth, 0.0), max_depth_ref) / max_depth_ref
    risk = (prob * 0.5) + (norm_depth * 0.5)
    return float(min(1.0, max(0.0, risk)))

def _determine_risk_level(risk_score: float) -> str:
    if risk_score < 0.3: return "Low"
    elif risk_score < 0.7: return "Medium"
    else: return "High"

def _is_ocean_approx(lat: float, lon: float) -> bool:
    """Heuristic land-sea mask and country exclusion for India."""
    # 1. Strict Outer Bounding Box
    if not (8.1 <= lat <= 36.5 and 68.0 <= lon <= 97.5):
        return True
        
    # 2. Detailed Piecewise Coastline Mask (West Coast / Arabian Sea)
    if lat < 12.0:
        if lon < 74.8: return True # Kerala / South Karnataka
    elif lat < 16.0:
        if lon < 73.5: return True # Central Karnataka / Goa
    elif lat < 20.0:
        if lon < 72.5: return True # Maharashtra / Mumbai
    elif lat < 24.0:
        if lon < 68.5: return True # Gujarat (Saurashtra)
        
    # 3. Detailed Piecewise Coastline Mask (East Coast / Bay of Bengal)
    if lat < 11.0:
        if lon > 79.8: return True # Southern TN
    elif lat < 14.0:
        if lon > 80.2: return True # Northern TN / Chennai
    elif lat < 18.0:
        if lon > 82.5: return True # Andhra Coast
    elif lat < 21.0:
        if lon > 87.0: return True # Odisha / West Bengal
    
    # 4. Neighbor Exclusions (Simplified Polygons/Rects)
    # Pakistan (NW)
    if lon < 71 and lat < 30: return True
    if lon < 73 and lat >= 30: return True
    
    # China/Tibet (North)
    if lat > 32.5 and lon > 80.0: return True
    if lat > 29.5 and lon > 91.0: return True
    
    # Nepal (North Central)
    if 26.2 < lat < 30.5 and 80.0 < lon < 88.5: return True
    # Bhutan (North East)
    if 26.5 < lat < 28.5 and 88.5 < lon < 92.2: return True
    # Bangladesh (East)
    if 20.8 < lat < 26.8 and 88.1 < lon < 92.7: return True
    # Myanmar (SE)
    if 10.0 < lat < 23.5 and lon > 93.5: return True
    if lat < 20.0 and lon > 92.0: return True
    
    return False

@app.post("/generate-dataset")
def generate_dataset(
    force: bool = False,
    x_api_key: Optional[str] = Header(None, alias="X-API-KEY"),
) -> Dict[str, Any]:
    verify_api_key(x_api_key, require_admin=True)
    generate_dataset_main()
    return {"status": "ok", "message": "Dataset generated."}

@app.post("/train")
def train(
    x_api_key: Optional[str] = Header(None, alias="X-API-KEY"),
) -> Dict[str, Any]:
    verify_api_key(x_api_key, require_admin=True)
    # Clear cache before training so new models load after
    global _PREDICTOR_CACHE
    _PREDICTOR_CACHE = None
    train_main()
    return {"status": "ok", "message": "Model trained."}

@app.get("/model/version")
def get_model_version() -> Dict[str, Any]:
    return get_latest_model_metadata() or {}

@app.post("/predict-grid")
def predict_grid(
    payload: GridFeatures,
    x_api_key: Optional[str] = Header(None, alias="X-API-KEY"),
) -> Dict[str, Any]:
    verify_api_key(x_api_key, require_admin=False)
    predictor = get_predictor()
    
    if not payload.points:
        return {"predictions": [], "time_steps": [{"index": 0, "label": "Typical Scenario"}]}
    
    points_input = np.array(payload.points, dtype=float)
    lats = points_input[:, 0]
    lons = points_input[:, 1]
    
    INDIA_LAT_MIN, INDIA_LAT_MAX = 8.0, 37.0
    INDIA_LON_MIN, INDIA_LON_MAX = 68.0, 97.0
    
    in_bounds = (lats >= INDIA_LAT_MIN) & (lats <= INDIA_LAT_MAX) & (lons >= INDIA_LON_MIN) & (lons <= INDIA_LON_MAX)
    valid_indices = np.where(in_bounds)[0]
    
    if len(valid_indices) == 0:
        return {"predictions": [], "time_steps": [{"index": 0, "label": "Typical Scenario"}]}
    
    valid_lats = lats[valid_indices]
    valid_lons = lons[valid_indices]
    land_mask = np.array([not _is_ocean_approx(lat, lon) for lat, lon in zip(valid_lats, valid_lons)])
    land_indices = valid_indices[land_mask]
    
    if len(land_indices) == 0:
        return {"predictions": [], "time_steps": [{"index": 0, "label": "Typical Scenario"}]}
    
    land_lats = lats[land_indices]
    land_lons = lons[land_indices]
    
    static_batch = lookup_static_features_batch(land_lats, land_lons)
    rain_batch = np.full((len(land_indices), 24), 5.0)
    
    # Regional biases
    # 1. Northeast (Assam/Brahmaputra)
    rain_batch[(land_lats > 24) & (land_lons > 90), -1] += 30
    # 2. West Coast (Kerala/Karnataka/Maharashtra) - prone to monsoon flooding
    rain_batch[(land_lats > 8) & (land_lats < 20) & (land_lons > 72.0) & (land_lons < 74.5), -1] += 30
    # 3. Ganga Basin (Bihar/UP)
    rain_batch[(land_lats > 24) & (land_lats < 26) & (land_lons > 80) & (land_lons < 87), -1] += 20
    
    preds_batch = predictor.predict_batch(rain_batch, static_batch)
    
    results = []
    depths = preds_batch["flood_depth"]
    probs = preds_batch["flood_probability"]
    level_counts = {"Low": 0, "Medium": 0, "High": 0}
    
    for i in range(len(land_indices)):
        risk_score = _calculate_risk_score(depths[i], probs[i])
        risk_level = _determine_risk_level(risk_score)
        level_counts[risk_level] += 1
        results.append({
            "lat": float(land_lats[i]),
            "lon": float(land_lons[i]),
            "depth": float(depths[i]),
            "flood_probability": float(probs[i]),
            "risk_score": float(risk_score),
            "risk_level": risk_level,
            "is_water": False,
            "time_index": 0,
            "timestamp": "Typical",
        })
    
    logger.info(f"Grid prediction finished. Land points: {len(results)}. Levels: {level_counts}")
    return {"predictions": results, "time_steps": [{"index": 0, "label": "Typical Scenario"}]}

@app.get("/predict-realtime")
def predict_realtime(
    lat: float,
    lon: float,
    horizon_hours: int = 24,
    x_api_key: Optional[str] = Header(None, alias="X-API-KEY"),
) -> Dict[str, Any]:
    verify_api_key(x_api_key, require_admin=False)
    predictor = get_predictor()
    
    offsets = [(0, 0), (0.02, 0), (-0.02, 0), (0, 0.02), (0, -0.02)]
    try:
        precip_data = fetch_hourly_precip(lat, lon, past_hours=24, future_hours=horizon_hours)
    except OpenMeteoError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
        
    past_precip = np.array(precip_data["past_precip_mm"])
    results = []
    for d_lat, d_lon in offsets:
        p_lat, p_lon = lat + d_lat, lon + d_lon
        if _is_ocean_approx(p_lat, p_lon): continue
        static_feats = lookup_static_features(p_lat, p_lon)
        pred = predictor.predict_point(past_precip, static_feats)
        risk_score = _calculate_risk_score(pred["flood_depth"], pred["flood_probability"])
        risk_level = _determine_risk_level(risk_score)
        results.append({
            "lat": p_lat, "lon": p_lon,
            "flood_depth": pred["flood_depth"],
            "inundation_prob": pred["flood_probability"],
            "risk_score": risk_score,
            "risk_level": risk_level,
            "is_water": False,
            "forecasts": {"sarima": pred["forecast_sarima"], "lstm": pred["forecast_lstm"]},
            "current_features": static_feats
        })

    if not results:
        raise HTTPException(status_code=400, detail="Location is outside supported area.")

    return {
        "predictions": results,
        "rainfall_chart": {
            "timestamps": precip_data.get("timestamps", [])[-48:],
            "values": precip_data.get("precip_mm", [])[-48:],
        }
    }

class ExplainRequest(BaseModel):
    features: Optional[List[float]] = None
    lat: Optional[float] = None
    lon: Optional[float] = None

@app.post("/explain-point")
def explain_point(
    payload: ExplainRequest,
    x_api_key: Optional[str] = Header(None, alias="X-API-KEY"),
) -> Dict[str, Any]:
    verify_api_key(x_api_key, require_admin=False)
    try:
        import shap
    except ImportError:
        raise HTTPException(status_code=503, detail="SHAP not installed.")
    
    predictor = get_predictor()
    scaler = predictor.scaler
    reg = predictor.xgboost_reg

    if payload.features is not None:
        x = np.array(payload.features, dtype=float).reshape(1, -1)
    elif payload.lat is not None and payload.lon is not None:
        lat, lon = payload.lat, payload.lon
        base_rain = 5.0
        if lat > 24 and lon > 90: base_rain += 20
        if 10 < lat < 20 and 73 < lon < 76: base_rain += 15
        static_feats = lookup_static_features(lat, lon)
        vec = [
            base_rain, base_rain*0.2, base_rain, base_rain, base_rain, 0.0, 0.0,
            static_feats["dem"], static_feats["flow_accumulation"],
            static_feats["impervious_fraction"], static_feats["soil_cn"], static_feats["sewer_capacity"]
        ]
        x = np.array(vec, dtype=float).reshape(1, -1)
    else:
        raise HTTPException(status_code=400, detail="Must provide features or lat/lon.")

    x_scaled = scaler.transform(x)
    obj = joblib.load("artifacts/scaler.joblib")
    feature_names = obj["feature_cols"]
    
    explainer = shap.TreeExplainer(reg)
    shap_values = explainer.shap_values(x_scaled)
    sv = shap_values[0] if isinstance(shap_values, list) else shap_values
    if len(sv.shape) > 1: sv = sv[0]
        
    return {
        "feature_names": feature_names,
        "shap_values": sv.tolist(),
        "base_value": float(explainer.expected_value if np.isscalar(explainer.expected_value) else explainer.expected_value[0]),
    }
