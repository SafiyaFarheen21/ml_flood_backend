"""
Model registry utility to manage and load model versions.
"""

import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, Tuple

import joblib

logger = logging.getLogger(__name__)


def get_latest_model_version() -> Optional[str]:
    """
    Get the latest model version folder name from artifacts/models/xgboost/.
    Returns None if using legacy flat structure.
    
    Returns:
        Version folder name (e.g., "version-20250102_123456") or None if none found.
    """
    base_dir = Path("artifacts/models/xgboost")
    if not base_dir.exists():
        return None

    version_dirs = [
        d.name
        for d in base_dir.iterdir()
        if d.is_dir() and d.name.startswith("version-")
    ]

    if not version_dirs:
        return None

    # Sort by timestamp in folder name (format: version-YYYYMMDD_HHMMSS)
    version_dirs.sort(reverse=True)
    return version_dirs[0]


def load_latest_models() -> Tuple[object, object, object, Dict]:
    """
    Load the latest XGBoost models and scaler.
    Supports both versioned folders and legacy flat structure.
    
    Returns:
        Tuple of (scaler, regressor, classifier, metadata_dict)
    
    Raises:
        FileNotFoundError: If no models found or required files missing.
    """
    version = get_latest_model_version()
    base_dir = Path("artifacts/models/xgboost")
    
    # Try versioned folder first
    if version is not None:
        model_dir = base_dir / version
        reg_path = model_dir / "xgboost_reg.joblib"
        clf_path = model_dir / "xgboost_clf.joblib"
        metadata_path = model_dir / "metadata.json"
    else:
        # Fall back to legacy flat structure
        model_dir = base_dir
        reg_path = model_dir / "xgboost_reg.joblib"
        clf_path = model_dir / "xgboost_clf.joblib"
        metadata_path = None
    
    scaler_path = Path("artifacts/scaler.joblib")

    if not reg_path.exists():
        raise FileNotFoundError(f"Regressor model not found: {reg_path}")
    if not clf_path.exists():
        raise FileNotFoundError(f"Classifier model not found: {clf_path}")
    if not scaler_path.exists():
        raise FileNotFoundError(f"Scaler not found: {scaler_path}")

    scaler_obj = joblib.load(scaler_path)
    scaler = scaler_obj["scaler"]
    reg = joblib.load(reg_path)
    clf = joblib.load(clf_path)

    metadata = {}
    if metadata_path and metadata_path.exists():
        with open(metadata_path, "r", encoding="utf-8") as f:
            metadata = json.load(f)
    elif version:
        metadata["version"] = version

    logger.info("Loaded models from: %s", model_dir)
    return scaler, reg, clf, metadata


def get_latest_model_metadata() -> Dict:
    """
    Get metadata for the latest model version.
    
    Returns:
        Dictionary with model metadata, or empty dict if not found.
    """
    version = get_latest_model_version()
    if version is None:
        return {}

    metadata_path = Path("artifacts/models/xgboost") / version / "metadata.json"
    if not metadata_path.exists():
        return {"version": version, "metadata_file": "not_found"}

    with open(metadata_path, "r", encoding="utf-8") as f:
        metadata = json.load(f)
    metadata["version"] = version
    return metadata


def create_version_folder() -> Path:
    """
    Create a new versioned folder for saving models.
    
    Returns:
        Path to the created version folder.
    """
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    version_name = f"version-{timestamp}"
    version_dir = Path("artifacts/models/xgboost") / version_name
    version_dir.mkdir(parents=True, exist_ok=True)
    return version_dir

