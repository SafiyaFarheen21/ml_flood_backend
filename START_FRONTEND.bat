@echo off
REM Start frontend server only

cd /d "%~dp0\frontend"

if not exist "node_modules" (
    echo Installing dependencies...
    call npm install
)

if not exist ".env" (
    echo Creating .env file...
    echo VITE_API_URL=http://127.0.0.1:8080> .env
    echo VITE_API_KEY=dev-test-key>> .env
    echo VITE_ADMIN_KEY=dev-admin-key>> .env
)

echo Starting frontend on http://localhost:3000
call npm run dev



