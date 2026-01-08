Write-Host "Starting Flood Prediction System..."
Write-Host "1. Starting Backend (Uvicorn)..."
Start-Process -FilePath "uvicorn" -ArgumentList "src.serve.app:app --reload --port 8080" -WorkingDirectory "c:\Users\Huma Tabassum\Downloads\ml_flood_backend" -WindowStyle Minimized

Write-Host "2. Starting Frontend (Vite)..."
Set-Location "c:\Users\Huma Tabassum\Downloads\ml_flood_backend\frontend"
npm run dev
