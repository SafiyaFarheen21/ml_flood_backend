# Simple Setup - Using dataset.parquet

## Training Dataset
- **File:** `data/processed/dataset.parquet`
- **This is your training dataset** - model trains ONCE on this
- After training, model predicts on NEW user data

## Train Model (One Time)

Run this:
```powershell
.\train_model.bat
```

Or manually:
```powershell
python -m src.models.train --model xgboost --dataset data/processed/dataset.parquet
```

## Start Server

```powershell
.\run_server.bat
```

## That's It!

- Model trains on `dataset.parquet` (ONE TIME)
- Users upload their data via API
- Model predicts on user data (EVERY TIME)



