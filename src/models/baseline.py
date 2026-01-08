import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Dict

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_squared_error, roc_auc_score
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier, XGBRegressor

from src.etl.feature_pipeline import (
    RNG_SEED,
    ROLL_WINDOWS,
    add_rolling_features,
    split_events,
)
from src.utils.model_registry import create_version_folder
from src.models.hybrid_models import SARIMARainfallModel, LSTMRainfallModel


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    )


def load_features() -> pd.DataFrame:
    path = os.path.join("data", "processed", "features.csv")
    if not os.path.exists(path):
        # Fallback to parquet just in case, but prefer csv
        parquet_path = path.replace(".csv", ".parquet")
        if os.path.exists(parquet_path):
            return pd.read_parquet(parquet_path)
        raise FileNotFoundError(f"Features file not found: {path}")
    return pd.read_csv(path)


def load_scaler_meta():
    """Load feature metadata saved by the ETL step."""
    scaler_path = os.path.join("artifacts", "scaler.joblib")
    obj = joblib.load(scaler_path)
    return obj["feature_cols"], obj["target_reg"], obj["target_cls"]


def train_xgboost_baseline(random_state: int = 42) -> Dict[str, str]:
    """
    Train a minimal XGBoost regressor + classifier pair and save artifacts
    under ``artifacts/models/xgboost``.
    """
    setup_logging()
    logging.info("Loading feature dataset...")
    df = load_features()
    feature_cols, target_reg, target_cls = load_scaler_meta()

    split_train = df["split"] == "train"
    split_val = df["split"] == "val"
    split_test = df["split"] == "test"

    X_train = df.loc[split_train, feature_cols].values
    y_train_reg = df.loc[split_train, target_reg].values
    y_train_cls = df.loc[split_train, target_cls].values

    X_val = df.loc[split_val, feature_cols].values
    y_val_reg = df.loc[split_val, target_reg].values
    y_val_cls = df.loc[split_val, target_cls].values

    X_test = df.loc[split_test, feature_cols].values
    y_test_reg = df.loc[split_test, target_reg].values
    y_test_cls = df.loc[split_test, target_cls].values

    depth_model = XGBRegressor(
        n_estimators=50,
        max_depth=3,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=random_state,
        n_jobs=2,
        tree_method="hist",
    )

    flood_model = XGBClassifier(
        n_estimators=50,
        max_depth=3,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=random_state,
        n_jobs=2,
        tree_method="hist",
        use_label_encoder=False,
        eval_metric="logloss",
    )

    logging.info("Training depth regression model...")
    depth_model.fit(X_train, y_train_reg)

    logging.info("Training inundation classification model...")
    flood_model.fit(X_train, y_train_cls)

    def rmse(y_true, y_pred) -> float:
        if len(y_true) == 0:
            return 0.0
        return float(np.sqrt(mean_squared_error(y_true, y_pred)))

    # Handle empty validation/test sets gracefully
    depth_rmse_val = 0.0
    depth_rmse_test = 0.0
    auc_val = 0.0
    auc_test = 0.0

    if len(X_val) > 0:
        depth_val_pred = depth_model.predict(X_val)
        flood_val_proba = flood_model.predict_proba(X_val)[:, 1]
        depth_rmse_val = rmse(y_val_reg, depth_val_pred)
        auc_val = float(roc_auc_score(y_val_cls, flood_val_proba))

    if len(X_test) > 0:
        depth_test_pred = depth_model.predict(X_test)
        flood_test_proba = flood_model.predict_proba(X_test)[:, 1]
        depth_rmse_test = rmse(y_test_reg, depth_test_pred)
        auc_test = float(roc_auc_score(y_test_cls, flood_test_proba))

    logging.info(
        "Depth RMSE (val=%.4f, test=%.4f), Flood AUC (val=%.4f, test=%.4f)",
        depth_rmse_val,
        depth_rmse_test,
        auc_val,
        auc_test,
    )

    models_dir = os.path.join("artifacts", "models", "xgboost")
    os.makedirs(models_dir, exist_ok=True)
    depth_path = os.path.join(models_dir, "xgboost_reg.joblib")
    flood_path = os.path.join(models_dir, "xgboost_clf.joblib")

    logging.info("Saving models under %s", models_dir)
    joblib.dump(depth_model, depth_path)
    joblib.dump(flood_model, flood_path)

    return {
        "models_dir": models_dir,
        "reg_model_path": depth_path,
        "clf_model_path": flood_path,
    }


def train_xgboost_with_dataset(dataset_path: str, random_state: int = 42) -> Dict[str, str]:
    """
    Load dataset from path, run ETL if needed, train XGBoost models,
    and save to versioned folder.
    
    Args:
        dataset_path: Path to dataset parquet file
        random_state: Random seed for training
    
    Returns:
        Dictionary with paths to saved models
    """
    setup_logging()
    
    if not os.path.exists(dataset_path):
        raise FileNotFoundError(f"Dataset not found: {dataset_path}")
    
    logging.info("Loading dataset from %s", dataset_path)
    if dataset_path.endswith(".csv"):
        df_raw = pd.read_csv(dataset_path)
    else:
        df_raw = pd.read_parquet(dataset_path)
    
    df = df_raw.copy()
    
    # Check if features.csv exists and is newer than dataset
    features_path = os.path.join("data", "processed", "features.csv")
    use_existing_features = False
    
    if os.path.exists(features_path):
        feat_mtime = os.path.getmtime(features_path)
        ds_mtime = os.path.getmtime(dataset_path)
        if feat_mtime > ds_mtime:
            logging.info("Using existing features.parquet (newer than dataset)")
            use_existing_features = True
    
    if use_existing_features:
        if features_path.endswith(".csv"):
            df = pd.read_csv(features_path)
        else:
            df = pd.read_parquet(features_path)
        # Load scaler metadata
        scaler_path = os.path.join("artifacts", "scaler.joblib")
        if os.path.exists(scaler_path):
            scaler_obj = joblib.load(scaler_path)
            feature_cols = scaler_obj["feature_cols"]
            target_reg = scaler_obj["target_reg"]
            target_cls = scaler_obj["target_cls"]
        else:
            raise FileNotFoundError("Scaler not found. Run ETL pipeline first.")
    else:
        # Scale features
        # Add rolling features
        logging.info("Adding rolling features to raw data...")
        df = add_rolling_features(df)
        
        # Add SARIMA and LSTM placeholder features
        df.loc[:, "sarima_forecast"] = 0.0
        df.loc[:, "lstm_forecast"] = 0.0

        # Split events
        events = df["event_id"].unique()
        train_e, val_e, test_e = split_events(events)

        feature_cols = [
            "rainfall",
            "runoff",
            "rainfall_roll1h",
            "rainfall_roll6h",
            "rainfall_roll24h",
            "sarima_forecast",
            "lstm_forecast",
            "dem",
            "flow_accumulation",
            "impervious_fraction",
            "soil_cn",
            "sewer_capacity",
        ]
        target_reg = "flood_depth"
        target_cls = "inundation_flag"

        # 1. Train SARIMA/LSTM on regional rainfall series
        # For simplicity in synthetic data, we train one global seasonal pattern
        logging.info("Training SARIMA/LSTM on rainfall time-series...")
        # Get mean rainfall over time for the whole region to train seasonal model
        regional_series = df.groupby("time_step")["rainfall"].mean()
        
        sarima_model = SARIMARainfallModel()
        sarima_model.fit(regional_series)
        
        lstm_model = LSTMRainfallModel(lookback=min(24, len(regional_series)-1))
        lstm_model.fit(regional_series.values)

        # 2. Populate forecast features
        # In a real system, we'd do this per-location, here we use regional forecast for speed
        df["sarima_forecast"] = sarima_model.predict(steps=len(regional_series)).mean()
        # For LSTM, we could do more complex mapping, but let's keep it consistent
        df["lstm_forecast"] = lstm_model.predict(regional_series.values)

        def map_split(eid: int) -> str:
            if len(train_e) > 0 and eid in train_e:
                return "train"
            if len(val_e) > 0 and eid in val_e:
                return "val"
            if len(test_e) > 0 and eid in test_e:
                return "test"
            return "train"
        
        df["split"] = df["event_id"].apply(map_split)
        
        # Scale features
        scaler = StandardScaler()
        train_mask = df["split"] == "train"
        scaler.fit(df.loc[train_mask, feature_cols].values)
        df[feature_cols] = scaler.transform(df[feature_cols].values)
        
        # Save scaler
        os.makedirs("artifacts", exist_ok=True)
        scaler_path = os.path.join("artifacts", "scaler.joblib")
        joblib.dump(
            {
                "scaler": scaler,
                "feature_cols": feature_cols,
                "target_reg": target_reg,
                "target_cls": target_cls,
                "sarima": sarima_model,
                "lstm": lstm_model
            },
            scaler_path,
        )
        logging.info("Saved scaler and hybrid models to %s", scaler_path)
    
    # Prepare training data
    split_train = df["split"] == "train"
    split_val = df["split"] == "val"
    split_test = df["split"] == "test"
    
    X_train = df.loc[split_train, feature_cols].values
    y_train_reg = df.loc[split_train, target_reg].values
    y_train_cls = df.loc[split_train, target_cls].values
    
    X_val = df.loc[split_val, feature_cols].values if len(df.loc[split_val]) > 0 else np.array([]).reshape(0, len(feature_cols))
    y_val_reg = df.loc[split_val, target_reg].values if len(df.loc[split_val]) > 0 else np.array([])
    y_val_cls = df.loc[split_val, target_cls].values if len(df.loc[split_val]) > 0 else np.array([])
    
    X_test = df.loc[split_test, feature_cols].values if len(df.loc[split_test]) > 0 else np.array([]).reshape(0, len(feature_cols))
    y_test_reg = df.loc[split_test, target_reg].values if len(df.loc[split_test]) > 0 else np.array([])
    y_test_cls = df.loc[split_test, target_cls].values if len(df.loc[split_test]) > 0 else np.array([])
    
    # Train models
    depth_model = XGBRegressor(
        n_estimators=50,
        max_depth=3,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=random_state,
        n_jobs=2,
        tree_method="hist",
    )
    
    flood_model = XGBClassifier(
        n_estimators=50,
        max_depth=3,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=random_state,
        n_jobs=2,
        tree_method="hist",
        use_label_encoder=False,
        eval_metric="logloss",
    )
    
    logging.info("Training depth regression model...")
    depth_model.fit(X_train, y_train_reg)
    
    logging.info("Training inundation classification model...")
    flood_model.fit(X_train, y_train_cls)
    
    def rmse(y_true, y_pred) -> float:
        if len(y_true) == 0:
            return 0.0
        return float(np.sqrt(mean_squared_error(y_true, y_pred)))
    
    # Evaluate
    depth_rmse_val = 0.0
    depth_rmse_test = 0.0
    auc_val = 0.0
    auc_test = 0.0
    
    if len(X_val) > 0:
        depth_val_pred = depth_model.predict(X_val)
        flood_val_proba = flood_model.predict_proba(X_val)[:, 1]
        depth_rmse_val = rmse(y_val_reg, depth_val_pred)
        auc_val = float(roc_auc_score(y_val_cls, flood_val_proba))
    
    if len(X_test) > 0:
        depth_test_pred = depth_model.predict(X_test)
        flood_test_proba = flood_model.predict_proba(X_test)[:, 1]
        depth_rmse_test = rmse(y_test_reg, depth_test_pred)
        auc_test = float(roc_auc_score(y_test_cls, flood_test_proba))
    
    logging.info(
        "Depth RMSE (val=%.4f, test=%.4f), Flood AUC (val=%.4f, test=%.4f)",
        depth_rmse_val,
        depth_rmse_test,
        auc_val,
        auc_test,
    )
    
    # Save to versioned folder
    version_dir = create_version_folder()
    reg_path = version_dir / "xgboost_reg.joblib"
    clf_path = version_dir / "xgboost_clf.joblib"
    
    logging.info("Saving models to %s", version_dir)
    joblib.dump(depth_model, reg_path)
    joblib.dump(flood_model, clf_path)
    
    # Save metadata
    metadata = {
        "dataset_path": dataset_path,
        "train_samples": int(len(X_train)),
        "val_samples": int(len(X_val)),
        "test_samples": int(len(X_test)),
        "depth_rmse_val": float(depth_rmse_val),
        "depth_rmse_test": float(depth_rmse_test),
        "flood_auc_val": float(auc_val),
        "flood_auc_test": float(auc_test),
        "feature_cols": feature_cols,
        "target_reg": target_reg,
        "target_cls": target_cls,
        "created_at": datetime.utcnow().isoformat(),
        "random_state": random_state,
    }
    
    metadata_path = version_dir / "metadata.json"
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)
    
    logging.info("Saved metadata to %s", metadata_path)
    
    return {
        "models_dir": str(version_dir),
        "reg_model_path": str(reg_path),
        "clf_model_path": str(clf_path),
        "version": version_dir.name,
    }


if __name__ == "__main__":
    train_xgboost_baseline()
