import joblib
import numpy as np
import os
import sys

sys.path.append(os.getcwd())

from src.models.hybrid_models import HybridFloodPredictor
from src.realtime.static_features import lookup_static_features
from src.serve.app import _load_models, _calculate_risk_score

def run():
    scaler, reg, clf = _load_models()
    scaler_data = joblib.load("artifacts/scaler.joblib")
    predictor = HybridFloodPredictor(scaler_data.get("sarima"), scaler_data.get("lstm"), reg, clf, scaler=scaler)
    
    past_rain = np.array([5.0] * 24)
    
    # Bangalore
    static_b = lookup_static_features(12.97, 77.59)
    pred_b = predictor.predict_point(past_rain, static_b)
    risk_b = _calculate_risk_score(pred_b["flood_depth"], pred_b["flood_probability"])
    print(f"BANGALORE: Depth={pred_b['flood_depth']:.2f}, Prob={pred_b['flood_probability']:.2f}, Risk={risk_b:.2f}")
    
    # Assam
    static_a = lookup_static_features(26.14, 91.73)
    pred_a = predictor.predict_point(past_rain, static_a)
    risk_a = _calculate_risk_score(pred_a["flood_depth"], pred_a["flood_probability"])
    print(f"ASSAM: Depth={pred_a['flood_depth']:.2f}, Prob={pred_a['flood_probability']:.2f}, Risk={risk_a:.2f}")

if __name__ == "__main__":
    run()
