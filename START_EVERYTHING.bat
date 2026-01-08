@echo off
REM ========================================
REM START BACKEND + FRONTEND TOGETHER
REM ========================================

setlocal enabledelayedexpansion

cd /d "%~dp0"
set PYTHONUTF8=1

echo.
echo ========================================
echo FLOOD PREDICTION SYSTEM - FULL STARTUP
echo ========================================
echo.

REM Step 1: Setup Backend
echo [1/4] Checking backend setup...
if not exist ".venv" (
    echo Creating Python virtual environment...
    python -m venv .venv
)

call ".venv\Scripts\activate.bat"

REM Install backend dependencies if needed
python -c "import fastapi" 2>nul
if errorlevel 1 (
    echo Installing backend dependencies...
    pip install -q -r requirements.txt
)

REM Check if python-multipart is installed
python -c "import multipart" 2>nul
if errorlevel 1 (
    echo Installing python-multipart...
    pip install -q python-multipart
)

REM Step 2: Check if model exists
echo [2/4] Checking model...
if not exist "artifacts\models\xgboost\xgboost_reg.joblib" (
    echo WARNING: Model not found. Training model...
    if exist "data\processed\dataset.parquet" (
        python -m src.models.train --model xgboost --dataset data\processed\dataset.parquet
    ) else (
        echo ERROR: No training dataset found. Please run setup first.
        pause
        exit /b 1
    )
) else (
    echo Model found.
)

REM Step 3: Start Backend
echo [3/4] Starting backend server...
netstat -ano | findstr :8080 | findstr LISTENING >nul
if not errorlevel 1 (
    echo Port 8080 is busy. Stopping existing server...
    for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8080 ^| findstr LISTENING') do (
        taskkill /F /PID %%a >nul 2>&1
    )
    timeout /t 2 /nobreak >nul
)

start "Flood-Backend" cmd /k "cd /d %~dp0 && .venv\Scripts\python.exe -m uvicorn src.serve.app:app --host 0.0.0.0 --port 8080"
echo Backend starting on http://localhost:8080
timeout /t 3 /nobreak >nul

REM Step 4: Setup Frontend
echo [4/4] Setting up frontend...
cd frontend

if not exist "node_modules" (
    echo Installing frontend dependencies (this may take a minute)...
    call npm install
)

REM Create .env if it doesn't exist
if not exist ".env" (
    echo Creating .env file...
    echo VITE_API_URL=http://127.0.0.1:8080> .env
    echo VITE_API_KEY=dev-test-key>> .env
    echo VITE_ADMIN_KEY=dev-admin-key>> .env
)

REM Start Frontend
echo Starting frontend server...
start "Flood-Frontend" cmd /k "cd /d %~dp0\frontend && npm run dev"

cd ..

echo.
echo ========================================
echo STARTUP COMPLETE!
echo ========================================
echo.
echo Backend:  http://localhost:8080
echo Frontend: http://localhost:3000
echo API Docs: http://localhost:8080/docs
echo.
echo Both servers are running in separate windows.
echo Close the windows to stop the servers.
echo.
echo Press any key to exit this window...
pause >nul

endlocal



