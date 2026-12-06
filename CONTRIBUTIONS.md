# Upstream Reuse & Original Contributions (`CONTRIBUTIONS.md`)

**Author:** Amir Hossein Enayati  
**Upstream Base:** [`predictivelabsai/FastBI`](https://github.com/predictivelabsai/FastBI) (`MIT`, commit `e663188c90026118a769788c4e7ca5098c915721`)

---

## 1. Inherited / Adapted from FastBI (MIT)

1. **API Envelope & Health Schema Idioms** (`web/api_core.py` -> `backend/app/core/api_models.py`):
   - Reused `ErrorDetail`, `ErrorEnvelope`, `PaginationMeta`, and `HealthResponse` Pydantic models with explicit MIT attribution.
2. **Tabular Chart Mapping Idioms** (`web/charts.py` -> `backend/app/charts/mapper.py`):
   - Adapted numeric coercion (`_num`) and bar/line/pie/row/kpi shape conventions from tabular `(columns, rows)` SQL outputs.
3. **Git Provenance**:
   - Cloned upstream directly (`upstream` remote preserved) so full commit history remains inspectable in `git log`.

---

## 2. Removed Upstream Bloat (Scope Reduction)

- Removed Neo4j / GraphRAG (`graph_db.py`, `Dockerfile.neo4j`, `web/graph_*.py`), FAISS RAG (`rag.py`), FastHTML/HTMX UI (`web_app.py`, `web/views.py`, `web/landing.py`), Frappe ERP migrations (`scripts/frappe_doctype_to_schema.py`), Google/Suite auth, BYOK encryption, and Coolify deployment scripts.

---

## 3. Original Engineering Additions by Amir Hossein Enayati

| Area | Original Implementation |
|---|---|
| **Synthetic Iranian E-Commerce & Logistics Warehouse** | `backend/scripts/seed_db.py` (`seed=20260401`, ref date `2026-03-31`, 8 tables, 7,200 orders, 11,641 items, 713 returns, integer Toman `IRT`, pre-Norooz seasonality, zone SLA delays). |
| **Bilingual Semantic Layer & Normalizer** | `backend/app/semantic/metrics.yaml`, `layer.py`, `normalizer.py` (6 formal KPIs, 1:N join fan-out CTE guard, `ي`/`ك`/ZWNJ/Persian digit & colloquial normalization). |
| **Multi-Layer SQL Security Firewall** | `backend/app/security/sql_validator.py` & `backend/app/db/executor.py` (SQLGlot AST allowlist, `WITH RECURSIVE` block, `mode=ro` URI, `PRAGMA query_only`, SQLite `set_authorizer`, 2.5s `set_progress_handler`, concurrency semaphore). |
| **Deterministic Chart Grounding Verifier** | `verify_chart_grounding()` in `backend/app/charts/mapper.py` guaranteeing every plotted point matches SQL result rows verbatim. |
| **Finite-State Analytical Agent** | `backend/app/agent/workflow.py`, `demo_planner.py`, `provider.py` (7 inspectable stages, bilingual executive summaries, follow-up context carryover, ambiguity clarification, out-of-schema handling, OpenAI-compatible/Ollama adapter, labeled deterministic demo mode). |
| **Persian-First Bilingual B2B UI** | `frontend/` (React 19 + TypeScript + Tailwind + Recharts, RTL/LTR toggle, live Overview filters, AI Analyst + Agent Trace Inspector, Data Explorer, Evaluation & Security dashboard, accessible `<dialog>` tour). |
| **Reproducible Eval & Test Suite** | `backend/evals/eval_cases.json` (28 cases), `run_eval.py` (+ 13 AST security checks), and 30 pytest tests across `backend/tests/`. |
