# Start backend and frontend
$env:DATABASE_URL = "postgresql://postgres:1234@localhost:5432/voting_system"
$env:TF_USE_LEGACY_KERAS = "1"
$env:TF_KERAS = "1"

# Check if venv exists
if (-not (Test-Path ".\.venv")) {
    Write-Host "Virtual environment not found!" -ForegroundColor Red
    exit 1
}

# Start Backend
Write-Host "Starting Backend..." -ForegroundColor Green
$backendProcess = Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PWD'; `$env:DATABASE_URL = '$env:DATABASE_URL'; `$env:TF_USE_LEGACY_KERAS = '1'; `$env:TF_KERAS = '1'; .\.venv\Scripts\Activate.ps1; uvicorn backend.main:app --host 127.0.0.1 --port 5000 --reload" -PassThru

# Start Frontend
Write-Host "Starting Frontend..." -ForegroundColor Green
$frontendProcess = Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PWD\Frontend'; npm run dev" -PassThru

Write-Host "Servers started." -ForegroundColor Cyan
Write-Host "Backend: http://127.0.0.1:5000"
Write-Host "Frontend: http://localhost:3000"
