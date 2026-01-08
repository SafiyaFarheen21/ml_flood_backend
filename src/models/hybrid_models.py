import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
import joblib
import os
from pathlib import Path

# Try to import optional ML libraries
try:
    from statsmodels.tsa.statespace.sarimax import SARIMAX
    _HAS_STATSMODELS = True
except ImportError:
    _HAS_STATSMODELS = False

try:
    import tensorflow as tf
    from tensorflow.keras.models import Sequential, load_model
    from tensorflow.keras.layers import LSTM, Dense
    _HAS_TENSORFLOW = True
except ImportError:
    _HAS_TENSORFLOW = False

logger = logging.getLogger(__name__)

class SARIMARainfallModel:
    """SARIMA model for seasonal rainfall forecasting."""
    def __init__(self, order=(1, 1, 1), seasonal_order=(1, 1, 1, 12)):
        self.order = order
        self.seasonal_order = seasonal_order
        self.model_fit = None

    def fit(self, series: pd.Series):
        if not _HAS_STATSMODELS:
            logger.warning("statsmodels not installed. SARIMA fit skipped.")
            return
        try:
            model = SARIMAX(series, order=self.order, seasonal_order=self.seasonal_order)
            self.model_fit = model.fit(disp=False)
        except Exception as e:
            logger.error(f"SARIMA fit failed: {e}")

    def predict(self, steps: int = 24) -> np.ndarray:
        if self.model_fit is None:
            return np.zeros(steps)
        return self.model_fit.forecast(steps=steps).values

    def save(self, path: str):
        joblib.dump(self, path)

    @classmethod
    def load(cls, path: str):
        return joblib.load(path)

class LSTMRainfallModel:
    """Simple LSTM model for rainfall time-series forecasting."""
    def __init__(self, lookback: int = 24):
        self.lookback = lookback
        self.model = None
        
    def _build_model(self):
        if not _HAS_TENSORFLOW: return
        model = Sequential([
            LSTM(32, input_shape=(self.lookback, 1)),
            Dense(1)
        ])
        model.compile(optimizer='adam', loss='mse')
        self.model = model

    def fit(self, series: np.ndarray, epochs: int = 5, batch_size: int = 32):
        if not _HAS_TENSORFLOW:
            logger.warning("tensorflow not installed. LSTM fit skipped.")
            return
        
        self._build_model()
        
        X, y = [], []
        for i in range(len(series) - self.lookback):
            X.append(series[i:i + self.lookback])
            y.append(series[i + self.lookback])
        
        X = np.array(X).reshape(-1, self.lookback, 1)
        y = np.array(y)
        
        if len(X) > 0:
            self.model.fit(X, y, epochs=epochs, batch_size=batch_size, verbose=0)

    def predict(self, recent_data: np.ndarray) -> float:
        if self.model is None or len(recent_data) < self.lookback:
            return 0.0
        
        input_data = recent_data[-self.lookback:].reshape(1, self.lookback, 1)
        return float(self.model.predict(input_data, verbose=0)[0][0])

    def save(self, folder: str):
        if self.model:
            os.makedirs(folder, exist_ok=True)
            self.model.save(os.path.join(folder, "lstm_model.h5"))
            joblib.dump({"lookback": self.lookback}, os.path.join(folder, "lstm_meta.joblib"))

    @classmethod
    def load(cls, folder: str):
        obj = cls()
        meta = joblib.load(os.path.join(folder, "lstm_meta.joblib"))
        obj.lookback = meta["lookback"]
        obj.model = load_model(os.path.join(folder, "lstm_model.h5"))
        return obj

class HybridFloodPredictor:
    """Orchestrates predictions using SARIMA, LSTM, and XGBoost."""
    def __init__(self, sarima=None, lstm=None, xgboost_reg=None, xgboost_clf=None, scaler=None):
        self.sarima = sarima
        self.lstm = lstm
        self.xgboost_reg = xgboost_reg
        self.xgboost_clf = xgboost_clf
        self.scaler = scaler

    def predict_point(self, recent_rainfall: np.ndarray, static_features: Dict[str, float]) -> Dict[str, float]:
        """Predict flood depth and risk for a single point."""
        # 1. Forecast rainfall
        sarima_forecast = self.sarima.predict(steps=1)[0] if self.sarima else 0.0
        lstm_forecast = self.lstm.predict(recent_rainfall) if self.lstm else 0.0
        
        # 2. Build feature vector for XGBoost
        features = [
            recent_rainfall[-1] if len(recent_rainfall) > 0 else 0.0,
            recent_rainfall[-1] * 0.2, 
            recent_rainfall[-1],
            np.mean(recent_rainfall[-6:]) if len(recent_rainfall) >= 6 else np.mean(recent_rainfall),
            np.mean(recent_rainfall[-24:]) if len(recent_rainfall) >= 24 else np.mean(recent_rainfall),
            sarima_forecast,
            lstm_forecast,
            static_features.get('dem', 0.0),
            static_features.get('flow_accumulation', 0.0),
            static_features.get('impervious_fraction', 0.0),
            static_features.get('soil_cn', 80.0),
            static_features.get('sewer_capacity', 10.0)
        ]
        
        X = np.array(features).reshape(1, -1)
        if self.scaler: X = self.scaler.transform(X)
            
        depth = float(self.xgboost_reg.predict(X)[0]) if self.xgboost_reg else 0.0
        prob = float(self.xgboost_clf.predict_proba(X)[0, 1]) if self.xgboost_clf else 0.0
        
        return {
            "flood_depth": depth,
            "flood_probability": prob,
            "forecast_sarima": sarima_forecast,
            "forecast_lstm": lstm_forecast
        }

    def predict_batch(self, recent_rainfalls: np.ndarray, static_batch: Dict[str, np.ndarray]) -> Dict[str, np.ndarray]:
        """
        Vectorized prediction for a batch of points.
        recent_rainfalls: (N, 24) array of past rainfall histories.
        static_batch: dict of (N,) arrays for dem, flow_acc, etc.
        """
        n = recent_rainfalls.shape[0]
        
        # 1. Forecasts (simplified for batch typical scenario if needed, but keeping logic)
        # In typical scenario, recent_rainfalls are likely all the same per point but vectorized anyway
        # If we had N different series, we'd loop sarima/lstm, but here we vectorize where possible.
        
        # LSTM prediction is often fast on batch
        if self.lstm:
            # Reshape for LSTM: (N, 24, 1)
            lstm_in = recent_rainfalls.reshape(n, -1, 1)
            lstm_preds = self.lstm.model.predict(lstm_in, verbose=0).flatten()
        else:
            lstm_preds = np.zeros(n)
            
        # SARIMA is harder to vectorize, but if all rainfall is same 'typical', we do it once
        # For simplicity, if they are identical, use first. If not, use mean-approx.
        sarima_forecast = self.sarima.predict(steps=1)[0] if self.sarima else 0.0
        sarima_preds = np.full(n, sarima_forecast)
        
        # 2. Build Feature Matrix (N, 12)
        # Column names (from baseline.py):
        # rainfall, runoff, roll1h, roll6h, roll24h, sarima, lstm, dem, flow_acc, imperv, soil, sewer
        
        feat_matrix = np.zeros((n, 12))
        curr_rain = recent_rainfalls[:, -1]
        feat_matrix[:, 0] = curr_rain
        feat_matrix[:, 1] = curr_rain * 0.2
        feat_matrix[:, 2] = curr_rain
        feat_matrix[:, 3] = np.mean(recent_rainfalls[:, -6:], axis=1)
        feat_matrix[:, 4] = np.mean(recent_rainfalls[:, -24:], axis=1)
        feat_matrix[:, 5] = sarima_preds
        feat_matrix[:, 6] = lstm_preds
        feat_matrix[:, 7] = static_batch['dem']
        feat_matrix[:, 8] = static_batch['flow_accumulation']
        feat_matrix[:, 9] = static_batch['impervious_fraction']
        feat_matrix[:, 10] = static_batch['soil_cn']
        feat_matrix[:, 11] = static_batch['sewer_capacity']
        
        # 3. Scale & Predict
        if self.scaler:
            feat_matrix = self.scaler.transform(feat_matrix)
            
        depths = self.xgboost_reg.predict(feat_matrix) if self.xgboost_reg else np.zeros(n)
        probs = self.xgboost_clf.predict_proba(feat_matrix)[:, 1] if self.xgboost_clf else np.zeros(n)
        
        return {
            "flood_depth": depths,
            "flood_probability": probs,
        }

    def save(self, folder: str):
        path = Path(folder)
        path.mkdir(parents=True, exist_ok=True)
        if self.sarima: self.sarima.save(str(path / "sarima.joblib"))
        if self.lstm: self.lstm.save(str(path / "lstm"))
        if self.xgboost_reg: joblib.dump(self.xgboost_reg, str(path / "xgboost_reg.joblib"))
        if self.xgboost_clf: joblib.dump(self.xgboost_clf, str(path / "xgboost_clf.joblib"))

    @classmethod
    def load(cls, folder: str):
        path = Path(folder)
        sarima = SARIMARainfallModel.load(str(path / "sarima.joblib")) if (path / "sarima.joblib").exists() else None
        lstm = LSTMRainfallModel.load(str(path / "lstm")) if (path / "lstm").exists() else None
        xgboost_reg = joblib.load(str(path / "xgboost_reg.joblib")) if (path / "xgboost_reg.joblib").exists() else None
        xgboost_clf = joblib.load(str(path / "xgboost_clf.joblib")) if (path / "xgboost_clf.joblib").exists() else None
        
        scaler = None
        scaler_data_path = Path("artifacts/scaler.joblib")
        if scaler_data_path.exists():
            obj = joblib.load(scaler_data_path)
            scaler = obj.get("scaler")

        return cls(sarima, lstm, xgboost_reg, xgboost_clf, scaler)
