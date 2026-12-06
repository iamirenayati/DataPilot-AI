# DataPilot AI — Project Progress & Workstream Tracker

**Owner:** Amir Hossein Enayati  
**Upstream Foundation:** `https://github.com/predictivelabsai/FastBI` (`MIT`, commit `e663188c90026118a769788c4e7ca5098c915721`)  
**Target:** Recruiter-ready Persian-first (bilingual FA/EN) agentic BI analyst MVP for **ParsKala Express (پارس‌کالا اکسپرس)**

---

## Workstreams & Dependencies

| ID | Workstream | Status | Acceptance Criteria | Blockers / Notes |
|---|---|---|---|---|
| W1 | Upstream Audit & Provenance | `done` | FastBI cloned, MIT verified, SHA recorded (`e663188c...`), `upstream` remote preserved, out-of-scope Neo4j/FastHTML/Frappe bloat pruned, official logo staged | None |
| W2 | Synthetic Dataset & Semantic Layer | `done` | Deterministic `seed_db.py` (7,200 orders, 8 tables, 12 months to `2026-03-31`, integer Toman `IRT`), `metrics.yaml` (6 tested KPIs + synonyms), Persian normalizer | None |
| W3 | SQL Security Firewall & Chart Mapper | `done` | SQLGlot AST parser, strict table/column/function allowlist, `mode=ro` + `PRAGMA query_only` + `set_authorizer` + `set_progress_handler`, 100% SQL-grounded `ChartMapper` | None |
| W4 | Finite-State AI Workflow & FastAPI | `done` | 7-stage explicit state graph, OpenAI-compatible/Ollama adapter + labeled deterministic demo mode, REST endpoints + Windows `.js` MIME fix | None |
| W5 | Evaluation Harness & Pytest Suite | `done` | 28 reproducible eval cases (normalized result comparison) + 13 AST security checks + 30 pytest tests; deterministic vs unrun live-LLM separated | None |
| W6 | Bilingual Persian-First React Frontend | `done` | RTL/LTR toggle, light purple/indigo design matching official DataPilot AI logo, Overview filters, AI Analyst + Agent Trace Inspector, Data Explorer, Evaluation tab | None |
| W7 | Full-Stack E2E & Visual/RTL Audit | `done` | All 4 core E2E flows + RTL/LTR + 390px mobile verified in live Chromium with zero console/network errors; 6 real screenshots saved in `docs/screenshots/` | None |
| W8 | Recruiter-Ready Documentation | `done` | `README.md`, `CONTRIBUTIONS.md`, `THIRD_PARTY_NOTICES.md`, `DATA_DICTIONARY.md`, `ARCHITECTURE.md`, `SECURITY.md`, `EVALUATION.md`, `DEMO.md`, `.env.example`, startup scripts, Dockerfiles | None |

## Verified Test & Evaluation Log
- `backend\.venv\Scripts\python.exe backend\evals\run_eval.py`: **28/28 passed (100.0%)**, SQL Execution `100.0%`, Result Accuracy `100.0%`, Chart Grounding `100.0%`, Safety Rejection `100.0%`, Median Latency `15.71 ms`, P95 `67.89 ms`; Security Battery `13/13 passed (100.0%)`; Live LLM Suite `not_run`.
- `backend\.venv\Scripts\python.exe -m pytest backend\tests -v`: **30/30 passed**.
- `frontend`: `npm run build` (`tsc -b && vite build`) succeeded with zero errors.
- Live E2E Browser Audit (`http://127.0.0.1:8000`): Flows 1–4 passed in Persian RTL, English LTR, and `390x844` mobile viewports with zero console/network errors.
