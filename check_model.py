import joblib
import numpy as np
import os
import sys

# Add src to path
sys.path.append(os.getcwd())

from src.models.hybrid_models import HybridFloodPredictor
from src.realtime.static_features import lookup_static_features

def test_points():
    try:
        from src.serve.app import _load_models, _calculate_risk_score
        scaler, reg, clf = _load_models()
        
        scaler_data = joblib.load("artifacts/scaler.joblib")
        predictor = HybridFloodPredictor(scaler_data.get("sarima"), scaler_data.get("lstm"), reg, clf)
        
        points = [
            ("Bangalore", 12.97, 77.59),
            ("Guwahati (Assam)", 26.14, 91.73),
            ("Puri (Odisha)", 19.81, 85.83)
        ]
        
        print(f"{'City':<20} | {'Depth':<10} | {'Prob':<10} | {'Risk':<10}")
        print("-" * 60)
        
        for name, lat, lon in points:
            # Typical rainfall
            past_rain = np.array([5.0] * 24)
            static_feats = lookup_static_features(lat, lon)
            
            pred = predictor.predict_point(past_rain, static_feats)
            depth = pred["flood_depth"]
            prob = pred["flood_probability"]
            
            # Use app.py risk score calc
            from src.serve.app import _calculate_risk_score
            risk = _calculate_risk_score(depth, prob)
            
            print(f"{name:<20} | {depth:<10.2f} | {prob:<10.2f} | {risk:<10.2f}")

    except Exception as e:
        print(f"Test failed: {e}")

if __name__ == "__main__":
    test_points()
