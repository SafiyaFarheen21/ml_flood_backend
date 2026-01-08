@echo off
echo Checking if server is running on port 8080...
netstat -ano | findstr :8080

echo.
echo If you see LISTENING above, the server is running.
echo.
echo Access the API at:
echo   http://localhost:8080
echo   http://localhost:8080/docs
echo   http://localhost:8080/health
echo.
pause



