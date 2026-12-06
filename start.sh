#!/usr/bin/env bash
set -euo pipefail

if [ ! -f "backend/.venv/bin/python" ]; then
  python3 -m venv backend/.venv
  backend/.venv/bin/pip install -r backend/requirements.txt
fi

if [ ! -f "backend/data/datapilot_synthetic.sqlite" ]; then
  backend/.venv/bin/python backend/scripts/seed_db.py
fi

if [ ! -f "frontend/dist/index.html" ]; then
  (cd frontend && npm install && npm run build)
fi

echo "Starting DataPilot AI at http://127.0.0.1:8000 ..."
backend/.venv/bin/python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
