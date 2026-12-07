<p align="center">
  <img src="docs/assets/datapilot-logo.png" alt="DataPilot AI" width="320" />
</p>

<h1 align="center">DataPilot AI</h1>

<p align="center">
  <strong>Persian-First Bilingual Agentic BI Analyst for E-Commerce &amp; Logistics</strong><br/>
  دستیار هوشمند تحلیل داده دوزبانه (فارسی RTL / انگلیسی LTR) با دیوار آتش امنیتی SQLGlot و نمودارهای مستند به داده واقعی
</p>

<p align="center">
  <a href="https://github.com/iamirenayati/DataPilot-AI/actions/workflows/ci.yml"><img src="https://github.com/iamirenayati/DataPilot-AI/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <img src="https://img.shields.io/badge/License-MIT-5B2CE0.svg" alt="License: MIT" />
  <img src="https://img.shields.io/badge/Python-3.12+-3776AB.svg" alt="Python 3.12+" />
  <img src="https://img.shields.io/badge/React-19%20%2B%20TypeScript-61DAFB.svg" alt="React 19 + TypeScript" />
  <img src="https://img.shields.io/badge/Pytest-30%2F30%20Passed-10B981.svg" alt="Pytest 30/30" />
  <img src="https://img.shields.io/badge/Deterministic%20Eval-28%2F28%20(100%25)-10B981.svg" alt="Eval 28/28" />
  <img src="https://img.shields.io/badge/AST%20Security-13%2F13%20Blocked-0EA5E9.svg" alt="AST Security" />
  <a href="https://github.com/iamirenayati/DataPilot-AI/wiki"><img src="https://img.shields.io/badge/Docs-Wiki%20%26%20Guides-7A74F6.svg" alt="Wiki" /></a>
</p>

---

**DataPilot AI** is an agentic Business Intelligence analyst built for **ParsKala Express (پارس‌کالا اکسپرس)** — a realistic synthetic Iranian e-commerce &amp; last-mile logistics company. It translates natural-language questions (Persian or English) into **SQLGlot AST-validated read-only SQL**, executes against an isolated SQLite warehouse, renders **100% SQL-grounded interactive charts**, and inspects every reasoning stage transparently.

> **Guest Mode Ready (Zero API Key Required):** Runs out of the box in **Labeled Deterministic Demo Mode** executing real SQL on 7,200 synthetic orders (`seed=20260401`, reference date `2026-03-31`, currency `IRT / تومان`), and seamlessly upgrades to any **OpenAI-compatible** endpoint (OpenAI, Groq, OpenRouter) or **local Ollama** via `.env`.

---

## Live Screenshots

| Persian RTL Executive Overview | Persian AI Analyst + Grounded Chart + Trace |
|---|---|
| ![Overview FA](docs/screenshots/overview-fa.png) | ![Analyst FA](docs/screenshots/analyst-fa.png) |

| English LTR Root-Cause Analysis | Security Policy Shield (`DROP TABLE`) |
|---|---|
| ![Analyst EN](docs/screenshots/analyst-en-rootcause.png) | ![Security Refusal](docs/screenshots/security-refusal.png) |

| Verified 28-Case Evaluation &amp; 13-Case AST Security Dashboard |
|---|
| ![Evaluation Dashboard](docs/screenshots/evaluation-security.png) |

---

## Architecture Overview

```mermaid
flowchart LR
    UI["React 19 + TypeScript UI<br/>(Persian RTL / English LTR)"] -->|REST JSON| API["FastAPI Backend"]
    API --> WF["7-Stage Finite-State Agent"]
    WF -->|Demo Mode| DP["Deterministic Bilingual Planner<br/>(Persian Normalizer + Semantic YAML)"]
    WF -->|Optional .env| LLM["OpenAI-Compatible / Ollama Adapter"]
    DP --> VAL["SQLGlot AST Security Firewall"]
    LLM --> VAL
    VAL -->|Validated SELECT + LIMIT| EXEC["Read-Only SQLite Executor<br/>(mode=ro + query_only + set_authorizer + 2.5s timeout)"]
    EXEC -->|Raw Rows| MAP["Grounded Chart Mapper & Verifier"]
    EXEC -->|Raw Rows| SUM["Factual Bilingual Summarizer"]
    MAP --> API
    SUM --> API
```

---

## Key Capabilities

1. **Persian-First Bilingual BI (`fa` RTL / `en` LTR)**
   - True `dir="rtl"` / `dir="ltr"` switching, `Vazirmatn` + `Plus Jakarta Sans` typography, localized numerals, and strict **Toman (`IRT` / تومان)** unit hygiene.
   - Normalizes Arabic/Persian script variants (`ي`/`ك`/ZWNJ), Persian digits (`۰-۹`), and colloquial phrasing (`کدوم`, `چقدر بوده`, `تاخیر`, `مرجوعی`).
2. **YAML Semantic Layer (`backend/app/semantic/metrics.yaml`)**
   - Formal definitions and SQL formulas for `gross_revenue`, `net_revenue` (pre-aggregating `returns` by `order_id` to prevent `1:N` join fan-out), `average_order_value`, `return_rate`, `delay_rate`, and `repeat_purchase_rate`.
3. **Defense-in-Depth SQL Security Firewall**
   - **SQLGlot AST Validator:** Single non-recursive `SELECT`/`WITH`/`UNION`, allowlisted 8 tables/columns/functions, `LIMIT <= 500` clamping.
   - **SQLite Engine Safeguards:** URI `?mode=ro`, `PRAGMA query_only = ON`, C-level `set_authorizer`, `2.5s` `set_progress_handler` deadline, concurrency semaphore.
4. **100% SQL-Grounded Charts &amp; Agent Trace Inspector**
   - Deterministic chart selection (`kpi`, `line`, `bar`, `row`, `donut`, `grouped_bar`) verified via `verify_chart_grounding()`.
   - Structured 7-stage Agent Trace Inspector, CSV export, multi-turn follow-up carryover, ambiguity clarification, and **Observation vs. Causation** notices.

---

## Quick Start (< 60 Seconds)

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

Open **`http://127.0.0.1:8000`**. See **[`HOW_TO_USE.md`](HOW_TO_USE.md)** or the **[Wiki](docs/wiki/Home.md)** for full walkthroughs and live LLM setup.

---

## Optional Live LLM Configuration

Copy `.env.example` to `.env` (kept gitignored and server-side):

| Provider | `.env` Settings |
|---|---|
| **OpenAI / OpenRouter / Groq** | `LLM_PROVIDER=openai_compatible`, `LLM_BASE_URL=...`, `LLM_API_KEY=...`, `LLM_MODEL=...` |
| **Local Ollama** | `LLM_PROVIDER=ollama`, `OLLAMA_BASE_URL=http://localhost:11434`, `OLLAMA_MODEL=qwen2.5:7b-instruct` |

If a configured LLM provider is unreachable or blocks requests, domain queries transparently fall back to deterministic live SQL and free-form queries return a clean `LLM_PROVIDER_ERROR` without crashing.

---

## Verified Test &amp; Evaluation Metrics

Measured directly from the local test and evaluation runners:

| Check | Result |
|---|---|
| **Pytest Unit &amp; Integration Suite** (`pytest backend/tests -v`) | **30 / 30 passed** |
| **Deterministic Analytical Evaluation** (`python backend/evals/run_eval.py`) | **28 / 28 passed (100.0%)** |
| **SQL Execution Success / Normalized Result Accuracy** | **100.0% / 100.0%** |
| **Chart Grounding / Adversarial Safety Rejection** | **100.0% / 100.0%** |
| **Standalone SQLGlot AST Security Battery** | **13 / 13 passed (100.0%)** |
| **Frontend Production Build** (`npm run build`) | **Passed (0 TS/Vite errors)** |
| **Live LLM Suite** | `not_run` *(evaluated separately from deterministic suite)* |

---

## Upstream Provenance &amp; Licensing

- **Upstream Foundation:** [`predictivelabsai/FastBI`](https://github.com/predictivelabsai/FastBI) (`MIT License`, Copyright (c) 2026 Predictive Labs Ltd)
- **Exact Pinned Upstream Commit SHA:** `e663188c90026118a769788c4e7ca5098c915721` (Git history preserved)
- **Full Breakdown:** [`LICENSE`](LICENSE) · [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) · [`CONTRIBUTIONS.md`](CONTRIBUTIONS.md)

---

## Documentation &amp; Wiki

- **[`HOW_TO_USE.md`](HOW_TO_USE.md)** — Complete step-by-step usage guide
- **[Project Wiki (`docs/wiki/`)](docs/wiki/Home.md)** — Multi-page GitHub Wiki source
- **[`ARCHITECTURE.md`](ARCHITECTURE.md)** — Mermaid system, workflow, and security diagrams
- **[`DATA_DICTIONARY.md`](DATA_DICTIONARY.md)** — Synthetic ParsKala Express schema &amp; semantic KPIs
- **[`SECURITY.md`](SECURITY.md)** — Threat model &amp; SQL firewall guarantees
- **[`EVALUATION.md`](EVALUATION.md)** — Benchmark methodology &amp; verified results
- **[`DEMO.md`](DEMO.md)** — 60–90s recruiter demo script &amp; 5 interview engineering decisions
