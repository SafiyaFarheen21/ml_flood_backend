import joblib
import traceback
import os
from pathlib import Path

def debug():
    try:
        from src.utils.model_registry import get_latest_model_version
        version = get_latest_model_version()
        print(f"Latest version: {version}")
        
        reg_path = Path("artifacts/models/xgboost") / version / "xgboost_reg.joblib"
        print(f"Loading {reg_path}")
        reg = joblib.load(reg_path)
        print("Regressor loaded successfully")
    except Exception:
        traceback.print_exc()

if __name__ == "__main__":
    debug()
