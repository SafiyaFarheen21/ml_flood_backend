@echo off
REM Simple script to start the server and keep it running

setlocal enabledelayedexpansion

cd /d "%~dp0"
set PYTHONUTF8=1

echo ========================================
echo STARTING FLOOD PREDICTION BACKEND
echo ========================================
echo.

REM Activate venv
if not exist ".venv" (
    echo ERROR: Virtual environment not found!
    echo Please run: python -m venv .venv
    pause
    exit /b 1
)

call ".venv\Scripts\activate.bat"

REM Check if python-multipart is installed
python -c "import multipart" 2>nul
if errorlevel 1 (
    echo Installing python-multipart...
    pip install -q python-multipart
)

REM Check if port is busy
netstat -ano | findstr :8080 | findstr LISTENING >nul
if not errorlevel 1 (
    echo.
    echo WARNING: Port 8080 is already in use!
    echo.
    echo Stopping existing server...
    for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8080 ^| findstr LISTENING') do (
        taskkill /F /PID %%a >nul 2>&1
    )
    timeout /t 2 /nobreak >nul
    echo.
)

REM Check if model exists
if not exist "artifacts\models\xgboost\xgboost_reg.joblib" (
    echo.
    echo WARNING: Model not found!
    echo The server will start but predictions won't work.
    echo Run setup_once.bat to train the model first.
    echo.
    timeout /t 3 /nobreak
)

echo ========================================
echo SERVER STARTING...
echo ========================================
echo.
echo Server URL: http://localhost:8080
echo API Docs:   http://localhost:8080/docs
echo Health:     http://localhost:8080/health
echo.
echo Press Ctrl+C to stop the server
echo ========================================
echo.

uvicorn src.serve.app:app --host 0.0.0.0 --port 8080

endlocal



