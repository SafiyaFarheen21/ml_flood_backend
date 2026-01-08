import sys
import os
import json
from starlette.testclient import TestClient
from src.serve.app import app

client = TestClient(app)
API_KEY = "dev-test-key"
HEADERS = {"X-API-KEY": API_KEY}

def test_predict_grid():
    print("Testing /predict-grid...")
    payload = {
        "points": [
            [22.5, 82.5], # Land
            [10.0, 76.0], # Land
            [15.0, 70.0], # Ocean
        ]
    }
    resp = client.post("/predict-grid", json=payload, headers=HEADERS)
    assert resp.status_code == 200, f"Failed: {resp.text}"
    data = resp.json()
    preds = data["predictions"]
    
    print(f"Received {len(preds)} predictions from 3 input points (1 ocean).")
    for p in preds:
        assert "risk_score" in p
        assert "risk_level" in p
        assert "is_water" in p
        assert p["is_water"] is False

def test_predict_realtime():
    print("\nTesting /predict-realtime...")
    # Bangalore coordinates
    params = {"lat": 12.9716, "lon": 77.5946}
    resp = client.get("/predict-realtime", params=params, headers=HEADERS)
    assert resp.status_code == 200, f"Failed: {resp.text}"
    data = resp.json()
    
    # New structure: predictions inside response
    assert "predictions" in data
    assert len(data["predictions"]) > 0
    print(f"Received {len(data['predictions'])} neighborhood predictions.")
    
    pred = data["predictions"][0]
    assert "risk_score" in pred
    assert "flood_depth" in pred
    assert "is_water" in pred
    
    assert "rainfall_chart" in data
    assert len(data["rainfall_chart"]["values"]) > 0

def test_explain_lat_lon():
    print("\nTesting /explain-point (lat/lon variant)...")
    payload = {"lat": 22.5, "lon": 82.5}
    resp = client.post("/explain-point", json=payload, headers=HEADERS)
    assert resp.status_code == 200, f"Failed: {resp.text}"
    data = resp.json()
    print("Explanation keys:", data.keys())
    assert "shap_values" in data
    assert "feature_names" in data
    assert len(data["shap_values"]) > 0

if __name__ == "__main__":
    try:
        test_predict_grid()
        test_predict_realtime()
        test_explain_lat_lon()
        print("\n✅ All Backend Tests Passed!")
    except Exception as e:
        print(f"\n❌ Test Failed: {e}")
        sys.exit(1)
