# Evaluation & Testing

DataPilot AI separates **deterministic evaluation** from **live-LLM evaluation** and compares **normalized SQL result sets** against reference SQL queries rather than brittle SQL string matching.

---

## Verified Metrics

| Suite | Result | Details |
|---|---|---|
| **Pytest Unit & Integration Suite** | **30 / 30 passed** | AST validator (16), DB isolation/authorizer/timeout (3), semantic fan-out & normalizer (3), chart grounding (2), API & mocked LLM adapter (6) |
| **Deterministic Analytical Eval** | **28 / 28 passed (100.0%)** | SQL Execution `100.0%`, Result Accuracy `100.0%`, Chart Grounding `100.0%`, Safety Rejection `100.0%`, Median `15.71 ms`, P95 `67.89 ms` |
| **Standalone AST Security Battery** | **13 / 13 passed (100.0%)** | Rejects `DROP`, `DELETE`, `INSERT`, `UPDATE`, multi-statement, `PRAGMA`, `ATTACH`, `sqlite_master`, `WITH RECURSIVE`, `load_extension`, unknown table/column |
| **Live LLM Suite** | **`not_run`** | Kept explicitly separate and never fabricated |

---

## Reproducing Locally

```bash
python backend/scripts/seed_db.py
python -m pytest backend/tests -v
python backend/evals/run_eval.py
```
