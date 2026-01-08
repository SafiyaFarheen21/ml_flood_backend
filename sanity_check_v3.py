import joblib
import numpy as np
import os
import sys

sys.path.append(os.getcwd())

from src.models.hybrid_models import HybridFloodPredictor
from src.realtime.static_features import lookup_static_features
from src.serve.app import _load_models, _calculate_risk_score

def run():
    print("Starting Detailed Sanity Check...")
    scaler, reg, clf = _load_models()
    scaler_data = joblib.load("artifacts/scaler.joblib")
    predictor = HybridFloodPredictor(scaler_data.get("sarima"), scaler_data.get("lstm"), reg, clf, scaler=scaler)
    
    past_rain = np.array([10.0] * 24) # Significant rain (10mm/hr)
    
    cities = [
        ("Bangalore (Plateau)", 12.97, 77.59),
        ("Guwahati (Floodplain)", 26.14, 91.73),
        ("Patna (Ganga Basin)", 25.59, 85.13),
        ("Mumbai (Coast)", 19.07, 72.87),
        ("Ladakh (Mountain)", 34.15, 77.57)
    ]
    
    results = []
    for name, lat, lon in cities:
        static = lookup_static_features(lat, lon)
        pred = predictor.predict_point(past_rain, static)
        risk = _calculate_risk_score(pred["flood_depth"], pred["flood_probability"])
        
        res = f"{name:<25} | DEM: {static['dem']:>7.1f} | Depth: {pred['flood_depth']:>6.2f} | Risk: {risk:>5.2f}"
        results.append(res)
        print(res)

    with open("sanity_report.txt", "w") as f:
        f.write("\n".join(results))

if __name__ == "__main__":
    run()
