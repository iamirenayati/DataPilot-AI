# DataPilot AI — Quick Start (Windows PowerShell)
$ErrorActionPreference = "Stop"

if (-not (Test-Path "backend\.venv\Scripts\python.exe")) {
    Write-Host "Creating Python virtual environment..."
    uv venv backend/.venv
    uv pip install --python backend/.venv/Scripts/python.exe -r backend/requirements.txt
}

if (-not (Test-Path "backend\data\datapilot_synthetic.sqlite")) {
    Write-Host "Seeding deterministic synthetic database..."
    backend\.venv\Scripts\python.exe backend\scripts\seed_db.py
}

if (-not (Test-Path "frontend\dist\index.html")) {
    Write-Host "Building frontend production bundle..."
    Push-Location frontend
    npm install
    npm run build
    Pop-Location
}

Write-Host "Starting DataPilot AI at http://127.0.0.1:8000 ..."
backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
