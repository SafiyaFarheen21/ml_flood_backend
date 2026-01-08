@echo off
setlocal enabledelayedexpansion

REM Global settings
set PROJECT_ROOT=%~dp0
cd /d "%PROJECT_ROOT%"
set PYTHONUTF8=1

REM Create virtual environment
if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)

REM Activate venv
call ".venv\Scripts\activate.bat"

REM Install requirements
echo Installing requirements...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

REM Generate dataset only if it doesn't exist
if not exist "data\processed\dataset.parquet" (
    echo Generating dataset (grid=20, events=4)...
    python src\generation\generate_dataset.py --grid 20 --events 4
) else (
    echo Dataset already exists, skipping generation...
)

REM Train model only if dataset exists and model not found
if exist "data\processed\dataset.parquet" (
    python -c "import os, glob; import sys; sys.exit(0 if glob.glob('artifacts/models/xgboost/version-*/xgboost_reg.joblib') else 1)"
    if errorlevel 1 (
        echo Training XGBoost model on dataset.parquet...
        python -m src.models.train --model xgboost --dataset data\processed\dataset.parquet
    ) else (
        echo Model already trained, skipping training...
    )
) else (
    echo Dataset not found. Generate it first.
)

REM Start FastAPI server in new window
echo Starting FastAPI server on port 8080...
start "flood-backend" cmd /c ".venv\Scripts\python.exe -m uvicorn src.serve.app:app --host 0.0.0.0 --port 8080"

echo All steps completed. API is starting on http://localhost:8080
endlocal
