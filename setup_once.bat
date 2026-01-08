@echo off
REM One-time setup script: Generate training dataset and train model
REM After running this once, users can upload their own data for predictions

setlocal enabledelayedexpansion

REM Global settings
set PROJECT_ROOT=%~dp0
cd /d "%PROJECT_ROOT%"
set PYTHONUTF8=1

REM Create virtual environment if needed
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

REM Generate training dataset
echo ========================================
echo Step 1: Generating training dataset...
echo ========================================
if not exist "data\processed\huge_dataset.parquet" (
    echo Generating training dataset (grid=50, events=200)...
    python src\generation\generate_huge_dataset.py --grid 50 --events 200
) else (
    echo Training dataset already exists. Use --force to regenerate.
)

REM Train model
echo ========================================
echo Step 2: Training XGBoost model...
echo ========================================
python -m src.models.train --model xgboost --dataset data\processed\huge_dataset.parquet

echo ========================================
echo Setup complete!
echo ========================================
echo.
echo The model is now trained and ready.
echo Users can now upload their own data for predictions.
echo.
echo To start the server, run:
echo   uvicorn src.serve.app:app --host 0.0.0.0 --port 8080
echo.
echo Or use run_all.bat which will skip setup if already done.
echo.
endlocal



