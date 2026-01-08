@echo off
REM Start server on port 8080 (or 8081 if 8080 is busy)

setlocal enabledelayedexpansion

REM Global settings
set PROJECT_ROOT=%~dp0
cd /d "%PROJECT_ROOT%"
set PYTHONUTF8=1

REM Activate venv
if exist ".venv" (
    call ".venv\Scripts\activate.bat"
) else (
    echo ERROR: Virtual environment not found. Run run_all.bat first.
    pause
    exit /b 1
)

REM Check if python-multipart is installed
python -c "import multipart" 2>nul
if errorlevel 1 (
    echo Installing python-multipart...
    pip install python-multipart
)

REM Check if port 8080 is available
netstat -ano | findstr :8080 | findstr LISTENING >nul
if errorlevel 1 (
    set PORT=8080
    echo Starting server on port 8080...
) else (
    set PORT=8081
    echo Port 8080 is busy. Starting server on port 8081 instead...
    echo You can stop the existing server with: .\stop_server.bat
)

REM Start FastAPI server
echo ========================================
echo Starting FastAPI server on port %PORT%...
echo ========================================
echo.
echo Server will be available at: http://localhost:%PORT%
echo API docs at: http://localhost:%PORT%/docs
echo.
echo Press Ctrl+C to stop the server.
echo.
uvicorn src.serve.app:app --host 0.0.0.0 --port %PORT%

endlocal



