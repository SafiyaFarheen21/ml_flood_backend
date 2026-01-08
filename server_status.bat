@echo off
echo ========================================
echo SERVER STATUS CHECK
echo ========================================
echo.

netstat -ano | findstr :8080 | findstr LISTENING >nul
if errorlevel 1 (
    echo [X] Server is NOT running on port 8080
    echo.
    echo To start the server, run:
    echo   .\start_server.bat
    echo.
) else (
    echo [✓] Server IS running on port 8080!
    echo.
    echo You can access it at:
    echo   http://localhost:8080/docs
    echo   http://localhost:8080/health
    echo.
    netstat -ano | findstr :8080 | findstr LISTENING
    echo.
)

pause



