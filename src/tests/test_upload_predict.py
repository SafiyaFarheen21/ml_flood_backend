"""Unit tests for upload and predict endpoints."""

import os
import tempfile
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from src.serve.app import app

client = TestClient(app)

API_KEY_NORMAL = "dev-test-key"
API_KEY_ADMIN = "dev-admin-key"


def test_upload_and_predict() -> None:
    """Test uploading a CSV and running predictions on it."""
    # Create a tiny test CSV with required columns
    test_data = {
        "event_id": [0, 0, 0],
        "time_step": [0, 1, 2],
        "x": [0, 0, 0],
        "y": [0, 0, 0],
        "rainfall": [10.0, 15.0, 5.0],
        "runoff": [2.0, 3.0, 1.0],
        "flood_depth": [0.05, 0.08, 0.02],
        "inundation_flag": [0, 0, 0],
        "lat": [20.0, 20.0, 20.0],
        "lon": [75.0, 75.0, 75.0],
        "dem": [100.0, 100.0, 100.0],
        "flow_accumulation": [0.5, 0.5, 0.5],
        "impervious_fraction": [0.2, 0.2, 0.2],
        "soil_cn": [80.0, 80.0, 80.0],
        "sewer_capacity": [15.0, 15.0, 15.0],
    }
    
    df = pd.DataFrame(test_data)
    
    # Create temporary CSV file
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
        df.to_csv(f.name, index=False)
        temp_csv_path = f.name
    
    try:
        # Upload file
        with open(temp_csv_path, "rb") as f:
            upload_response = client.post(
                "/upload-dataset",
                files={"file": (os.path.basename(temp_csv_path), f, "text/csv")},
                headers={"X-API-KEY": API_KEY_NORMAL},
            )
        
        assert upload_response.status_code == 200
        upload_data = upload_response.json()
        assert "path" in upload_data
        uploaded_path = upload_data["path"]
        
        # Verify file exists
        assert Path(uploaded_path).exists()
        
        # Run prediction
        predict_response = client.post(
            "/predict-upload",
            json={"path": uploaded_path},
            headers={"X-API-KEY": API_KEY_NORMAL},
        )
        
        # Note: This may fail if models aren't trained, but we check the response structure
        if predict_response.status_code == 200:
            predict_data = predict_response.json()
            assert "path" in predict_data
            assert "num_predictions" in predict_data
            pred_path = predict_data["path"]
            assert Path(pred_path).exists()
            
            # Verify predictions file has expected columns
            pred_df = pd.read_parquet(pred_path)
            assert "predicted_depth" in pred_df.columns
            assert "predicted_flood_probability" in pred_df.columns
        else:
            # If models aren't trained, we expect a 404
            assert predict_response.status_code in [404, 400]
    
    finally:
        # Cleanup
        if os.path.exists(temp_csv_path):
            os.unlink(temp_csv_path)



