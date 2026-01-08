import joblib
import traceback

try:
    obj = joblib.load('artifacts/scaler.joblib')
    print("Scaler loaded successfully")
except Exception:
    traceback.print_exc()
