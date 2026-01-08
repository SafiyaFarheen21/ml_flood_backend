@echo off
REM Quick start script - installs missing dependencies and starts server
REM Assumes model is already trained

setlocal enabledelayedexpansion

REM Global settings
set PROJECT_ROOT=%~dp0
cd /d "%PROJECT_ROOT%"
set PYTHONUTF8=1

REM Activate venv
if exist ".venv" (
    call ".venv\Scripts\activate.bat"
) else (
    echo Creating virtual environment...
    python -m venv .venv
    call ".venv\Scripts\activate.bat"
)

REM Install/upgrade requirements (especially python-multipart)
echo Installing/updating requirements...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

REM Check if model exists
if exist "artifacts\models\xgboost\xgboost_reg.joblib" (
    echo Model found. Starting server...
) else if exist "artifacts\models\xgboost\version-*" (
    echo Model found. Starting server...
) else (
    echo WARNING: No trained model found!
    echo Run setup_once.bat first to train the model.
    pause
    exit /b 1
)

REM Start FastAPI server
echo ========================================
echo Starting FastAPI server on port 8080...
echo ========================================
echo.
echo Server will be available at: http://localhost:8080
echo API docs at: http://localhost:8080/docs
echo.
uvicorn src.serve.app:app --host 0.0.0.0 --port 8080

endlocal



