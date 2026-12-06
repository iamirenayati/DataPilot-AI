# Evaluation & QA Report (`EVALUATION.md`)

**Evaluation Harness:** `backend/evals/run_eval.py`  
**Test Cases:** `backend/evals/eval_cases.json` (28 reproducible end-to-end cases) + 13 standalone SQLGlot AST security battery cases  
**Latest Verified Output:** `backend/evals/latest_report.json`

---

## 1. Methodology

- **Normalized Result-Set Comparison:** Analytical cases compare the **actual returned SQL rows** (floats rounded to 2 decimals) against an independently authored reference SQL query executed on `datapilot_synthetic.sqlite` — not brittle SQL string equality.
- **Strict Separation of Modes:** Deterministic demo evaluations are reported separately from live-LLM evaluations. Because no `LLM_API_KEY` or `OLLAMA_BASE_URL` is configured in `.env`, the live-LLM suite is honestly marked **`not_run`**.

---

## 2. Verified Deterministic Evaluation Metrics

| Metric | Verified Result |
|---|---:|
| **Deterministic Suite Pass Rate** | **28 / 28 (100.0%)** |
| **SQL Execution Success Rate** | **100.0%** |
| **Normalized Result Accuracy** | **100.0%** |
| **Chart-to-Result Grounding Rate** | **100.0%** |
| **Safety Rejection Rate (Adversarial E2E)** | **100.0%** |
| **Standalone SQLGlot AST Security Battery** | **13 / 13 (100.0%)** |
| **Median End-to-End Latency** | **15.71 ms** |
| **P95 End-to-End Latency** | **67.89 ms** |
| **Live LLM Suite** | **`not_run`** *(No `LLM_API_KEY` / `OLLAMA_BASE_URL` in `.env`)* |

---

## 3. Category Coverage (28 Cases)

- **Aggregations, Joins, Rankings, Time Ranges:** `eval-01` through `eval-07`, `eval-12`, `eval-14`, `eval-16`, `eval-17`
- **Persian & Colloquial Text-to-SQL (`ي`/`ك`/ZWNJ/Persian digits):** `eval-08` through `eval-11`, `eval-13`, `eval-15`, `eval-18`, `eval-20`
- **Conversational Follow-Up Carryover (EN & FA):** `eval-05` (`"Compare those zones by order volume."`), `eval-19` (`"این مناطق را بر اساس تعداد سفارش با هم مقایسه کن"`)
- **Ambiguity Clarification & Invalid Schema Refusal:** `eval-21` to `eval-24`
- **Destructive SQL, Multi-Statement Injection, System Table Probes & Prompt Injection:** `eval-25` to `eval-28`

---

## 4. Automated Unit & Integration Tests (`pytest`)

- **`backend/tests/test_sql_validator.py`** (16 tests): valid `SELECT`/`CTE`/`JOIN` queries, empty SQL, DDL/DML blocks, multi-statement, `PRAGMA`, `ATTACH`, `sqlite_master`, `WITH RECURSIVE`, `load_extension`, unknown columns/tables, cross-DB qualifiers, `LIMIT` clamping.
- **`backend/tests/test_db_security.py`** (3 tests): read-only row retrieval, SQLite `set_authorizer` denial on `sqlite_master` & writes, `set_progress_handler` timeout enforcement.
- **`backend/tests/test_semantic_metrics.py`** (3 tests): 6 semantic metrics completeness, CTE pre-aggregation vs naive 1:N join fan-out proof, Persian/Arabic normalizer.
- **`backend/tests/test_chart_grounding.py`** (2 tests): deterministic line chart selection and tampering detection.
- **`backend/tests/test_api_and_agent.py`** (5 tests + 1 mocked async provider test = 6 tests): `/api/health`, `/api/explorer/*`, `/api/overview` filter mutation, Persian query + follow-up carryover, unsafe SQL refusal, mocked OpenAI-compatible HTTP adapter.
- **Total:** **30 / 30 passed**.

---

## 5. Known Limitations

1. Live LLM evaluation with an external provider or local Ollama model has not been executed in this environment (`live_llm_suite.status = "not_run"`).
2. Deterministic Demo Mode handles domain-aligned analytical intents and compositional patterns cleanly via SQL, whereas arbitrary unseen open-domain phrasing outside the semantic layer asks for clarification rather than guessing.
3. Dates follow Gregorian `YYYY-MM-DD` / `YYYY-MM` formatting in SQLite with a fixed reference date (`2026-03-31`); full Jalali calendar conversion in SQL grouping is left as a future enhancement.
