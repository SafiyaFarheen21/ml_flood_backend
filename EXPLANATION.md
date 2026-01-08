# CLEAR EXPLANATION: Training vs Prediction

## The Simple Concept

**TRAINING DATASET** = What the model LEARNS from (happens ONCE)
**USER DATA** = What users upload for PREDICTIONS (happens every time)

---

## Current Status

### What Your Model Was Trained On:
- **File:** `data/processed/dataset.parquet` 
- **Size:** Small (20x20 grid, 4 events, 19,600 rows)
- **Location:** `data/processed/dataset.parquet`
- **Model Location:** `artifacts/models/xgboost/xgboost_reg.joblib` and `xgboost_clf.joblib`

### What You Should Have:
- **Training Dataset:** `data/processed/training_dataset.parquet` (larger, better quality)
- **Trained Model:** `artifacts/models/xgboost/version-YYYYMMDD_HHMMSS/` (versioned)

---

## The Complete Workflow

### PHASE 1: Setup (ONE TIME)

1. **Create Training Dataset**
   ```powershell
   python src/generation/generate_huge_dataset.py --grid 50 --events 200 --out-root data/processed
   move data/processed/huge_dataset.parquet data/processed/training_dataset.parquet
   ```
   - Creates: `data/processed/training_dataset.parquet`
   - This is the dataset the model will LEARN from
   - Contains: rainfall, runoff, terrain features, flood_depth, inundation_flag

2. **Train Model**
   ```powershell
   python -m src.models.train --model xgboost --dataset data/processed/training_dataset.parquet
   ```
   - Model learns patterns from training_dataset.parquet
   - Saves trained model to `artifacts/models/xgboost/version-*/`
   - Model is now "smart" and ready to predict

### PHASE 2: Prediction (EVERY TIME)

1. **User Uploads Data**
   - User uploads their own CSV/Parquet file via `/upload-dataset`
   - File saved to `uploads/user_data.csv`

2. **Model Predicts**
   - User calls `/predict-upload` with the file path
   - Model uses what it learned from training_dataset.parquet
   - Model predicts flood_depth and flood_probability for user's data
   - Returns predictions file: `uploads/predictions_user_data.parquet`

---

## Key Points

✅ **Training dataset** = Model learns from this ONCE
✅ **User data** = Model predicts on this EVERY TIME
✅ Model NEVER retrains on user data
✅ Model ONLY uses training knowledge to predict

---

## Files Structure

```
data/processed/
  ├── training_dataset.parquet    ← MODEL TRAINS ON THIS (ONE TIME)
  └── features.parquet            ← Processed features (auto-generated)

artifacts/models/xgboost/
  └── version-YYYYMMDD_HHMMSS/    ← TRAINED MODEL (ONE TIME)
      ├── xgboost_reg.joblib
      ├── xgboost_clf.joblib
      └── metadata.json

uploads/
  ├── user_data.csv               ← USER UPLOADS THIS (EVERY TIME)
  └── predictions_user_data.parquet ← MODEL PREDICTS THIS (EVERY TIME)
```

---

## Quick Setup Command

Run this ONCE to set everything up:

```powershell
.\setup_training.bat
```

This will:
1. Create `data/processed/training_dataset.parquet`
2. Train model on it
3. Save model to versioned folder

Then start server:
```powershell
.\run_server.bat
```

Then users can upload their data and get predictions!



