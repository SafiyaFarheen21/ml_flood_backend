@echo off
REM Stop any server running on port 8080

echo Finding process using port 8080...
netstat -ano | findstr :8080

echo.
echo Killing processes on port 8080...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8080 ^| findstr LISTENING') do (
    echo Killing process %%a
    taskkill /F /PID %%a
)

echo Done. Port 8080 should now be free.



