# Quick Start & Installation

## Prerequisites

- **Python:** 3.12+ (`uv` optional, standard `venv` supported)
- **Node.js:** 20+ (tested on Node 24 / npm 11)
- **Git** (optional: Docker & Docker Compose)

---

## 1. One-Command Startup

### Windows (PowerShell)
```powershell
git clone https://github.com/iamirenayati/DataPilot-AI.git
cd DataPilot-AI
.\start.ps1
```

### Linux / macOS
```bash
git clone https://github.com/iamirenayati/DataPilot-AI.git
cd DataPilot-AI
chmod +x start.sh && ./start.sh
```

### Docker Compose
```bash
docker compose up --build
```

Open **`http://127.0.0.1:8000`** in your browser. No sign-up or external database is required.

---

## 2. Manual Setup (Development Mode)

```bash
# Backend setup
python -m venv backend/.venv
backend/.venv/Scripts/python -m pip install -r backend/requirements.txt   # Linux/macOS: backend/.venv/bin/pip
backend/.venv/Scripts/python backend/scripts/seed_db.py
backend/.venv/Scripts/python backend/evals/run_eval.py

# Frontend build (or run `npm run dev` on port 5173)
cd frontend
npm install
npm run build
cd ..

# Start FastAPI (serves API + SPA on port 8000)
backend/.venv/Scripts/python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```
