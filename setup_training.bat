@echo off
REM ========================================
REM SETUP TRAINING DATASET AND TRAIN MODEL
REM ========================================
REM This creates ONE training dataset and trains the model ONCE
REM After this, the model can predict on any new user data

setlocal enabledelayedexpansion

cd /d "%~dp0"
set PYTHONUTF8=1

echo ========================================
echo TRAINING DATASET SETUP
echo ========================================
echo.
echo This will:
echo   1. Create training dataset (data/processed/training_dataset.parquet)
echo   2. Train model on this dataset ONCE
echo   3. Save trained model for future predictions
echo.
echo After this, users can upload their own data for predictions.
echo.
pause

REM Activate venv
if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)
call ".venv\Scripts\activate.bat"

REM Install requirements
echo.
echo Installing requirements...
python -m pip install --upgrade pip -q
python -m pip install -r requirements.txt -q

REM Step 1: Create training dataset
echo.
echo ========================================
echo STEP 1: Creating Training Dataset
echo ========================================
echo.

if exist "data\processed\training_dataset.parquet" (
    echo Training dataset already exists.
    echo Delete it first if you want to regenerate.
    echo.
) else (
    echo Generating training dataset (grid=50, events=200)...
    echo This creates a dataset with ~2.5 million rows for training.
    echo This may take 2-5 minutes...
    echo.
    python src\generation\generate_huge_dataset.py --grid 50 --events 200 --out-root "data/processed" --force
    if errorlevel 1 (
        echo ERROR: Failed to generate training dataset
        pause
        exit /b 1
    )
    
    REM Rename to training_dataset.parquet for clarity
    if exist "data\processed\huge_dataset.parquet" (
        move "data\processed\huge_dataset.parquet" "data\processed\training_dataset.parquet" >nul
        echo.
        echo Training dataset created: data\processed\training_dataset.parquet
    )
)

REM Step 2: Train model
echo.
echo ========================================
echo STEP 2: Training Model on Training Dataset
echo ========================================
echo.
echo Training XGBoost model on training_dataset.parquet...
echo This may take 1-3 minutes...
echo.

python -m src.models.train --model xgboost --dataset data/processed/training_dataset.parquet

if errorlevel 1 (
    echo.
    echo ERROR: Model training failed
    pause
    exit /b 1
)

echo.
echo ========================================
echo TRAINING COMPLETE!
echo ========================================
echo.
echo Training Dataset: data/processed/training_dataset.parquet
echo Trained Model: artifacts/models/xgboost/version-*/
echo.
echo The model is now ready to predict on NEW user data.
echo Users can upload their data via /upload-dataset endpoint.
echo.
echo To start the server:
echo   .\run_server.bat
echo.
pause

endlocal

