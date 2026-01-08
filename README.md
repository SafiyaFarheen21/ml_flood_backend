## ML-Powered Flood Prediction & Mapping Backend

**Workflow:** Train model once on a training dataset → Users upload their own data → Get flood predictions

This project is a fully runnable backend for flood prediction and mapping with:

- **Synthetic dataset generation**
- **ETL + feature engineering**
- **Baseline XGBoost models**
- **ConvLSTM (PyTorch Lightning) skeleton**
- **FastAPI serving layer**
- **Smoke tests (pytest)**

### Tech & Defaults

- **Python**: 3.10
- **Random seed**: 42
- **Location assumption**: Indian subcontinent (approx bbox: 8–37N, 68–97E)
- **Grid & events defaults**: `grid=50`, `events=200`, `min_duration=6`, `max_duration=48`
- **Small mode**: `grid=10`, `events=2` for fast tests

**Design choices (not fully specified in prompt):**

- **DEM & flow accumulation**:
  - DEM is created by combining smooth sinusoidal fields plus Gaussian-like valleys.
  - Flow accumulation is approximated as a smooth, inversely scaled function of DEM (low-lying areas have higher accumulation), not a true D8 implementation.
- **Runoff & routing**:
  - Runoff is approximated using an SCS-CN style formula applied per-cell, per-hour.
  - Routing is simplified to cumulative runoff modulated by an impervious fraction and sewer capacity; no full dynamic routing on a river network.
- **Serving predictions**:
  - The API **trains a real XGBoost model** on synthetic features, but for serving, predictions are computed with a simple heuristic based on rainfall magnitude and terrain proxies to keep inference logic lightweight and decoupled from the exact training feature set.
- **ConvLSTM**:
  - Provided as a **trainable skeleton** using PyTorch Lightning, with a simple dataset wrapper over the synthetic data; it is not used in smoke tests.

### Project Structure

- `src/generation/generate_dataset.py`: synthetic dataset generation.
- `src/generation/generate_huge_dataset.py`: wrapper for generating large datasets.
- `src/etl/feature_pipeline.py`: feature engineering + scaling + splits.
- `src/models/baseline.py`: XGBoost baseline (regressor + classifier).
- `src/models/convlstm.py`: ConvLSTM Lightning module + training helper.
- `src/models/train.py`: wrapper to train `xgboost` or `convlstm` with dataset selection.
- `src/serve/app.py`: FastAPI app with all specified endpoints.
- `src/utils/model_registry.py`: model version management utilities.
- `src/tests/test_smoke.py`: smoke test (dataset, train, /predict-grid).
- `src/tests/test_upload_predict.py`: tests for upload and predict endpoints.

### Quick Start

**Option 1: One-time setup then run server**
```powershell
cd "C:\Users\Huma Tabassum\Downloads\ml_flood_backend"

# First time: Setup (generates dataset and trains model - takes a few minutes)
.\setup_once.bat

# Then start server (every time you want to use it)
.\.venv\Scripts\activate.ps1
uvicorn src.serve.app:app --host 0.0.0.0 --port 8080
```

**Option 2: All-in-one (auto-skips setup if already done)**
```powershell
cd "C:\Users\Huma Tabassum\Downloads\ml_flood_backend"
.\run_all.bat
```

**Workflow:**
1. **One-time setup**: Generate training dataset and train model (run `setup_once.bat` or first run of `run_all.bat`)
2. **Start server**: Run `run_all.bat` or start uvicorn manually
3. **Users upload data**: Users upload their own CSV/Parquet files via `/upload-dataset`
4. **Get predictions**: Users call `/predict-upload` to get flood predictions on their data

### Running Tests

```powershell
cd "C:\Users\Huma Tabassum\Downloads\ml_flood_backend"
.\.venv\Scripts\activate.ps1
pytest
```

### API Keys

The API uses two authentication keys:

- **`dev-test-key`**: Normal user key for predictions and uploads
- **`dev-admin-key`**: Admin key for dataset generation, training, and force operations

All endpoints (except `/health`) require the `X-API-KEY` header.

### API Endpoints

#### Public Endpoints

- **`GET /health`**: Health check (no auth required)

#### User Endpoints (require `dev-test-key` or `dev-admin-key`)

These are the main endpoints for users to upload their data and get predictions:

- **`POST /upload-dataset`**: Upload your own CSV or Parquet file with flood-related data
- **`POST /predict-upload`**: Get flood predictions on your uploaded data. Automatically computes rolling features if `time_step` or `timestamp` column is present. Returns predictions with `predicted_depth` and `predicted_flood_probability` for each row.
- **`POST /predict-point`**: Predict flood depth and probability for a single point (requires feature vector)
- **`POST /predict-grid`**: Batch predictions for multiple points (requires feature vectors)
- **`GET /model/version`**: Get latest model version metadata
- **`POST /explain-point`**: Get SHAP explanations for a prediction (requires `shap` package)

#### Admin Endpoints (require `dev-admin-key`)

These are for initial setup (one-time):

- **`POST /generate-dataset`**: Generate training dataset (only needed once, skips if already exists)
- **`POST /train`**: Train XGBoost model on training dataset (only needed once)

### Example cURL Requests

Health (no auth):

```bash
curl -X GET "http://localhost:8080/health"
```

Predict point:

```bash
curl -X POST "http://localhost:8080/predict-point" ^
  -H "Content-Type: application/json" ^
  -H "X-API-KEY: dev-test-key" ^
  -d "{\"features\": [10.0, 2.0, 5.0, 8.0, 12.0, 3.0, 4.0, 6.0, 100.0, 0.5, 0.2, 80.0, 15.0]}"
```

Get model version:

```bash
curl -X GET "http://localhost:8080/model/version" ^
  -H "X-API-KEY: dev-test-key"
```

**User Workflow - Upload and Predict (Main Use Case):**

```bash
# Step 1: Upload your data file (CSV or Parquet)
curl -X POST "http://localhost:8080/upload-dataset" ^
  -H "X-API-KEY: dev-test-key" ^
  -F "file=@your_flood_data.csv"

# Response: {"path": "uploads/your_flood_data.csv", "filename": "your_flood_data.csv"}

# Step 2: Get predictions on your uploaded data
curl -X POST "http://localhost:8080/predict-upload" ^
  -H "Content-Type: application/json" ^
  -H "X-API-KEY: dev-test-key" ^
  -d "{\"path\": \"uploads/your_flood_data.csv\"}"

# Response: {"path": "uploads/predictions_your_flood_data.parquet", "num_predictions": 100}
# The predictions file contains your original data plus predicted_depth and predicted_flood_probability columns
```

**Required columns in user data:**
- Basic: `rainfall`, `runoff`, `dem`, `flow_accumulation`, `impervious_fraction`, `soil_cn`, `sewer_capacity`
- Optional: `time_step` or `timestamp` (if present, rolling features are computed automatically)
- Optional: `event_id`, `x`, `y` (helpful for grouping when computing rolling features)

Generate huge dataset (admin):

```bash
python src/generation/generate_huge_dataset.py --grid 100 --events 1000 --force
```

Train with specific dataset:

```bash
python -m src.models.train --model xgboost --dataset data/processed/huge_dataset.parquet
```

### Acceptance Criteria

After running:

- `data/processed/summary.json` **exists**.
- `artifacts/models/xgboost` **contains model files**.
- `src/serve/app.py` **exists** and `uvicorn src.serve.app:app --host 0.0.0.0 --port 8080` starts with no missing imports.
- `pytest` passes `src/tests/test_smoke.py`.
