@echo off
REM Simple script to train model on dataset.parquet

cd /d "%~dp0"
set PYTHONUTF8=1

echo Training model on dataset.parquet...
echo.

if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)
call ".venv\Scripts\activate.bat"

if not exist "data\processed\dataset.parquet" (
    echo ERROR: dataset.parquet not found!
    echo Generate it first with: python src\generation\generate_dataset.py
    pause
    exit /b 1
)

echo Training XGBoost model on dataset.parquet...
python -m src.models.train --model xgboost --dataset data/processed/dataset.parquet

if errorlevel 1 (
    echo.
    echo ERROR: Training failed
    pause
    exit /b 1
)

echo.
echo Training complete! Model saved to artifacts/models/xgboost/
echo.
pause



