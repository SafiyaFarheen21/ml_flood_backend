@echo off
REM Start both backend and frontend servers

setlocal enabledelayedexpansion

cd /d "%~dp0"
set PYTHONUTF8=1

echo ========================================
echo STARTING FLOOD PREDICTION SYSTEM
echo ========================================
echo.

REM Check if backend is already running
netstat -ano | findstr :8080 | findstr LISTENING >nul
if not errorlevel 1 (
    echo Backend already running on port 8080
) else (
    echo Starting Backend Server...
    call ".venv\Scripts\activate.bat"
    start "Flood-Backend" cmd /c "cd /d %~dp0 && .venv\Scripts\python.exe -m uvicorn src.serve.app:app --host 0.0.0.0 --port 8080"
    echo Backend starting on http://localhost:8080
    timeout /t 3 /nobreak >nul
)

echo.
echo Starting Frontend Server...
cd frontend
if not exist "node_modules" (
    echo Installing frontend dependencies...
    call npm install
)

start "Flood-Frontend" cmd /c "cd /d %~dp0\frontend && npm run dev"

echo.
echo ========================================
echo SERVERS STARTING
echo ========================================
echo.
echo Backend:  http://localhost:8080
echo Frontend: http://localhost:3000
echo API Docs: http://localhost:8080/docs
echo.
echo Both servers are starting in separate windows.
echo Close the windows to stop the servers.
echo.
pause



