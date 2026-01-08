@echo off
REM Start backend server only

cd /d "%~dp0"
set PYTHONUTF8=1

if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)

call ".venv\Scripts\activate.bat"

REM Install dependencies if needed
python -c "import fastapi" 2>nul
if errorlevel 1 (
    pip install -q -r requirements.txt
)

python -c "import multipart" 2>nul
if errorlevel 1 (
    pip install -q python-multipart
)

REM Stop existing server if running
netstat -ano | findstr :8080 | findstr LISTENING >nul
if not errorlevel 1 (
    echo Stopping existing server...
    for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8080 ^| findstr LISTENING') do (
        taskkill /F /PID %%a >nul 2>&1
    )
    timeout /t 2 /nobreak >nul
)

echo Starting backend server on http://localhost:8080
uvicorn src.serve.app:app --host 0.0.0.0 --port 8080



