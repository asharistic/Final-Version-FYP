$env:DATABASE_URL = "postgresql://postgres:1234@localhost:5432/voting_system"
$env:TF_USE_LEGACY_KERAS = "1"
$env:TF_KERAS = "1"
if (-not (Test-Path ".\.venv")) {
    Write-Error "Virtual environment not found!"
    exit 1
}
. \.venv\Scripts\Activate.ps1
uvicorn backend.main:app --host 127.0.0.1 --port 5000 --reload
