<p align="center">
  <img src="docs/assets/datapilot-logo.png" alt="DataPilot AI" width="320" />
</p>

<h1 align="center">DataPilot AI — Persian-First Agentic BI Analyst</h1>

<p align="center">
  <strong>Bilingual (Persian RTL / English LTR) AI Business Intelligence Analyst for ParsKala Express (پارس‌کالا اکسپرس)</strong><br/>
  Translates natural-language questions into <strong>SQLGlot AST-validated read-only SQL</strong>, live SQLite query results, <strong>100% SQL-grounded charts</strong>, and concise managerial summaries.
</p>

---

## Upstream Provenance & Licensing

- **Primary Upstream Foundation:** [`predictivelabsai/FastBI`](https://github.com/predictivelabsai/FastBI) (`MIT License`, Copyright (c) 2026 Predictive Labs Ltd)
- **Exact Pinned Upstream Commit SHA:** `e663188c90026118a769788c4e7ca5098c915721` (`upstream` Git remote and commit history preserved)
- **Attribution Files:** See [`LICENSE`](LICENSE), [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md), and [`CONTRIBUTIONS.md`](CONTRIBUTIONS.md) for the exact breakdown of inherited MIT idioms vs. original engineering by **Amir Hossein Enayati**.

---

## Screenshots (Captured from Live Running App)

| Persian RTL Executive Overview | Persian AI Analyst + Grounded Chart + Trace |
|---|---|
| ![Overview FA](docs/screenshots/overview-fa.png) | ![Analyst FA](docs/screenshots/analyst-fa.png) |

| English LTR Root-Cause Analysis | Security Policy Shield (`DROP TABLE`) |
|---|---|
| ![Analyst EN](docs/screenshots/analyst-en-rootcause.png) | ![Security Refusal](docs/screenshots/security-refusal.png) |

| Verified 28-Case Evaluation & 13-Case AST Security Dashboard |
|---|
| ![Evaluation Dashboard](docs/screenshots/evaluation-security.png) |

---

## What DataPilot AI Delivers

1. **Reproducible Synthetic Iranian E-Commerce & Logistics Dataset (`backend/scripts/seed_db.py`)**
   - Fixed deterministic seed (`20260401`) and fixed reference date (`2026-03-31`) covering 12 months (`2025-04-01` to `2026-03-31`).
   - 8 allowlisted tables (`delivery_zones`, `customers`, `products`, `orders` = 7,200 rows, `order_items` = 11,641 rows, `payments`, `shipments`, `returns` = 713 rows).
   - Monetary values stored consistently in integer **Iranian Toman (`IRT` / تومان)** — never mixed with Rial.
2. **Formal YAML Semantic Layer & Persian Normalizer (`backend/app/semantic/`)**
   - Machine-readable KPIs (`metrics.yaml`): `gross_revenue`, `net_revenue` (with CTE pre-aggregation preventing 1:N join fan-out), `average_order_value`, `return_rate`, `delay_rate`, and `repeat_purchase_rate`.
   - Normalizes Arabic/Persian `ي`/`ك`, ZWNJ, Persian digits (`۰-۹`), and colloquial Persian terms (`کدوم`, `چقدر بوده`, `تاخیر`, `مرجوعی`).
3. **Defense-in-Depth SQL Security Firewall (`backend/app/security/` + `backend/app/db/`)**
   - **SQLGlot AST Firewall:** Single non-recursive `SELECT`/`WITH`/`UNION`, allowlisted 8 tables/columns/functions, `LIMIT <= 500` clamping.
   - **SQLite Engine Isolation:** URI `?mode=ro`, `PRAGMA query_only = ON`, C-level `set_authorizer`, 2.5s `set_progress_handler` deadline, concurrency semaphore.
4. **Explicit 7-Stage Analytical Agent (`backend/app/agent/`)**
   - Transparently displays **Labeled Deterministic Demo Mode** (executing real SQL on the seed database) when no API key is set, plus an OpenAI-compatible & Ollama adapter (`provider.py`).
   - Supports conversational follow-ups, ambiguity clarification, out-of-schema refusal, and **Observation vs. Causation** flags.
5. **Bilingual Persian-First React + TypeScript UI (`frontend/`)**
   - Instant `fa` (RTL) / `en` (LTR) toggle, live Overview filters, AI Analyst with Agent Trace Inspector & CSV export, Data Explorer, Evaluation tab, and accessible `<dialog>` Quick Tour.

---

## Verified Test & Evaluation Results

All figures below were measured directly by running the project's test and evaluation suites (with live-LLM evaluation honestly marked `not_run` because no external API key is configured):

- **Pytest Unit & Integration Suite (`pytest backend/tests -v`):** **30 / 30 passed**
- **Deterministic Analytical Evaluation (`python backend/evals/run_eval.py`):** **28 / 28 passed (100.0%)**
  - SQL Execution Success: **100.0%** | Normalized Result Accuracy: **100.0%**
  - Chart Grounding Rate: **100.0%** | Adversarial Safety Rejection: **100.0%**
  - Median Latency: **15.71 ms** | P95 Latency: **67.89 ms**
- **Standalone SQLGlot AST Security Battery:** **13 / 13 passed (100.0%)**
- **Live LLM Suite:** `not_run` *(No `LLM_API_KEY` or `OLLAMA_BASE_URL` in `.env`)*

---

## Quick Start (< 60 Seconds)

### Option A — Windows PowerShell
```powershell
.\start.ps1
```

### Option B — Linux / macOS
```bash
chmod +x start.sh && ./start.sh
```

### Option C — Manual Commands
```bash
python -m venv backend/.venv
backend/.venv/Scripts/python -m pip install -r backend/requirements.txt   # Linux: backend/.venv/bin/pip
backend/.venv/Scripts/python backend/scripts/seed_db.py
cd frontend && npm install && npm run build && cd ..
backend/.venv/Scripts/python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```
Then open **`http://127.0.0.1:8000`**.

### Optional Live LLM Configuration
Copy `.env.example` to `.env` and fill in either `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL` (OpenAI-compatible) or `OLLAMA_BASE_URL` / `OLLAMA_MODEL`.

---

## Documentation Index

- [`ARCHITECTURE.md`](ARCHITECTURE.md) — Mermaid system, workflow, and security diagrams
- [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md) — Synthetic ParsKala Express schema & semantic KPI formulas
- [`SECURITY.md`](SECURITY.md) — Threat model & multi-layer SQL safeguards
- [`EVALUATION.md`](EVALUATION.md) — 28-case benchmark & test suite breakdown
- [`DEMO.md`](DEMO.md) — 60–90s demo script, portfolio metadata, and 5 interview engineering decisions
- [`CONTRIBUTIONS.md`](CONTRIBUTIONS.md) — Upstream FastBI vs. Amir Hossein Enayati original work
- [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) — MIT attribution & open-source notices
- [`PROGRESS.md`](PROGRESS.md) — Workstream log and verification status
