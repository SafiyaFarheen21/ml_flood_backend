# Training Dataset Setup - CLEAR EXPLANATION

## What You Have Right Now

**Current Model Training Status:**
- Your existing model in `artifacts/models/xgboost/` was trained on:
  - **Training Dataset:** `data/processed/dataset.parquet` (small: 20x20 grid, 4 events, 19,600 rows)
  - **Processed Features:** `data/processed/features.parquet` (with rolling features, scaled, split into train/val/test)

## What You Need

**ONE Training Dataset:**
- Location: `data/processed/training_dataset.parquet`
- Purpose: Model trains ONCE on this dataset
- After training: Model can predict on ANY new user-uploaded data

## The Workflow

1. **TRAINING PHASE (One Time):**
   - Generate/create `training_dataset.parquet`
   - Train model on this dataset
   - Model learns patterns from this data
   - Save trained model to `artifacts/models/xgboost/`

2. **PREDICTION PHASE (Every Time):**
   - User uploads their own data file (CSV/Parquet)
   - Model uses what it learned from training dataset
   - Model predicts flood risk on user's NEW data
   - Returns predictions

## Important Points

- **Training dataset** = What the model learns from (ONE TIME)
- **User data** = What users upload for predictions (EVERY TIME)
- Model NEVER retrains on user data
- Model ONLY uses its training knowledge to predict on user data



