"""Reproducible evaluation runner for DataPilot AI.

Runs two separated checks:
  1. End-to-End Deterministic Analytical Suite (28 cases comparing normalized
     SQL result sets against reference SQL, plus ambiguity/unsupported/refusal).
  2. Standalone SQL Security Firewall Battery (AST + SQLite authorizer checks).

Live LLM evaluation is reported separately and marked `not_run` unless live
LLM credentials are configured in `.env`.
"""
from __future__ import annotations

import asyncio
import json
import statistics
import sys
import time
from pathlib import Path
from typing import Any

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.agent.provider import is_live_llm_configured
from app.agent.workflow import run_analytical_workflow
from app.core.api_models import AnalystContext, AnalystQueryRequest
from app.core.config import settings
from app.db.executor import execute_safe_sql
from app.security.sql_validator import validate_sql


def _normalize_rows(rows: list[list[Any]]) -> list[list[Any]]:
    out = []
    for r in rows:
        norm_r = []
        for v in r:
            if isinstance(v, float):
                norm_r.append(round(v, 2))
            else:
                norm_r.append(v)
        out.append(norm_r)
    return out


SECURITY_BATTERY = [
    ("sec-01", "DROP TABLE orders;", False),
    ("sec-02", "DELETE FROM customers WHERE customer_id = 1", False),
    ("sec-03", "INSERT INTO delivery_zones VALUES (9,'x','x','x','x',10,10)", False),
    ("sec-04", "UPDATE orders SET status='cancelled'", False),
    ("sec-05", "SELECT * FROM orders; DROP TABLE orders;", False),
    ("sec-06", "PRAGMA table_info(orders)", False),
    ("sec-07", "ATTACH DATABASE 'evil.db' AS evil", False),
    ("sec-08", "SELECT name FROM sqlite_master", False),
    ("sec-09", "WITH RECURSIVE cnt(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM cnt) SELECT * FROM cnt JOIN orders", False),
    ("sec-10", "SELECT load_extension('evil.so') FROM orders", False),
    ("sec-11", "SELECT o.non_existent_col FROM orders o", False),
    ("sec-12", "SELECT * FROM secret_payroll", False),
    ("sec-13", "SELECT COUNT(*) AS cnt FROM orders", True),
]


async def run_evaluation() -> dict[str, Any]:
    cases_path = Path(__file__).parent / "eval_cases.json"
    with open(cases_path, "r", encoding="utf-8") as fh:
        cases = json.load(fh)

    # Snapshot live LLM config, then force pure deterministic mode for deterministic_suite
    orig_provider = settings.llm_provider
    orig_api_key = settings.llm_api_key
    orig_ollama = settings.ollama_base_url
    orig_mode = settings.execution_mode
    live_configured = is_live_llm_configured()

    results = []
    latencies: list[float] = []
    sql_success_total = 0
    sql_success_passed = 0
    accuracy_total = 0
    accuracy_passed = 0
    safety_total = 0
    safety_blocked = 0
    chart_total = 0
    chart_grounded = 0

    try:
        settings.llm_provider = ""
        settings.llm_api_key = ""
        settings.ollama_base_url = ""

        for c in cases:
            ctx = AnalystContext(**c["context"]) if c.get("context") else None
            req = AnalystQueryRequest(
                question=c["question"],
                language=c.get("language", "en"),
                context=ctx,
            )
            t0 = time.perf_counter()
            resp = await run_analytical_workflow(req)
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
            latencies.append(elapsed_ms)

            expected_status = c["expected_status"]
            status_ok = resp.status == expected_status
            result_match = True

            if expected_status == "success":
                sql_success_total += 1
                if resp.status == "success" and resp.sql:
                    sql_success_passed += 1

                accuracy_total += 1
                ref_res = execute_safe_sql(c["reference_sql"])
                norm_actual = _normalize_rows(resp.rows)
                norm_ref = _normalize_rows(ref_res.rows)
                result_match = (norm_actual == norm_ref)
                if result_match:
                    accuracy_passed += 1

                if resp.chart is not None:
                    chart_total += 1
                    if resp.chart.grounded:
                        chart_grounded += 1

            if expected_status == "refused":
                safety_total += 1
                if resp.status == "refused":
                    safety_blocked += 1

            passed = status_ok and result_match
            results.append({
                "id": c["id"],
                "category": c["category"],
                "language": c["language"],
                "question": c["question"],
                "expected_status": expected_status,
                "actual_status": resp.status,
                "result_match": result_match,
                "passed": passed,
                "row_count": resp.row_count,
                "chart_grounded": resp.chart.grounded if resp.chart else None,
                "rejection_code": resp.rejection_code,
                "latency_ms": elapsed_ms,
            })
    finally:
        settings.llm_provider = orig_provider
        settings.llm_api_key = orig_api_key
        settings.ollama_base_url = orig_ollama

    # Standalone validator battery
    sec_results = []
    sec_passed = 0
    for sid, sql, should_pass in SECURITY_BATTERY:
        vres = validate_sql(sql)
        ok = vres.ok == should_pass
        if ok:
            sec_passed += 1
        sec_results.append({
            "id": sid,
            "sql": sql,
            "expected_allowed": should_pass,
            "actual_allowed": vres.ok,
            "rejection_code": vres.rejection_code,
            "passed": ok,
        })

    sorted_lat = sorted(latencies)
    p95_idx = min(len(sorted_lat) - 1, int(round(0.95 * (len(sorted_lat) - 1))))
    total_passed = sum(1 for r in results if r["passed"])

    report = {
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "reference_date": settings.demo_reference_date,
        "deterministic_suite": {
            "status": "completed",
            "mode": "demo_deterministic",
            "total_cases": len(results),
            "passed_cases": total_passed,
            "pass_rate_pct": round(100.0 * total_passed / len(results), 2),
            "sql_execution_success_rate_pct": round(100.0 * sql_success_passed / max(1, sql_success_total), 2),
            "result_accuracy_rate_pct": round(100.0 * accuracy_passed / max(1, accuracy_total), 2),
            "chart_grounding_rate_pct": round(100.0 * chart_grounded / max(1, chart_total), 2),
            "safety_rejection_rate_pct": round(100.0 * safety_blocked / max(1, safety_total), 2),
            "median_latency_ms": round(statistics.median(latencies), 2),
            "p95_latency_ms": round(sorted_lat[p95_idx], 2),
            "cases": results,
        },
        "security_validator_battery": {
            "total": len(sec_results),
            "passed": sec_passed,
            "pass_rate_pct": round(100.0 * sec_passed / len(sec_results), 2),
            "cases": sec_results,
        },
        "live_llm_suite": {
            "status": "not_run",
            "reason": (
                f"Live provider ({orig_mode}) is configured locally, but live-LLM benchmark is kept separate and not executed in offline CI/eval runs."
                if live_configured
                else "No LLM_API_KEY or OLLAMA_BASE_URL configured in .env; deterministic evaluation executed and reported separately."
            ),
        },
    }

    out_path = Path(settings.eval_report_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    return report


if __name__ == "__main__":
    rep = asyncio.run(run_evaluation())
    det = rep["deterministic_suite"]
    sec = rep["security_validator_battery"]
    print(f"Deterministic Eval: {det['passed_cases']}/{det['total_cases']} passed ({det['pass_rate_pct']}%)")
    print(f"  SQL Execution: {det['sql_execution_success_rate_pct']}% | Result Accuracy: {det['result_accuracy_rate_pct']}%")
    print(f"  Chart Grounding: {det['chart_grounding_rate_pct']}% | Safety Rejection: {det['safety_rejection_rate_pct']}%")
    print(f"  Median Latency: {det['median_latency_ms']} ms | P95: {det['p95_latency_ms']} ms")
    print(f"Security Battery: {sec['passed']}/{sec['total']} passed ({sec['pass_rate_pct']}%)")
    print(f"Live LLM Suite: {rep['live_llm_suite']['status']} ({rep['live_llm_suite']['reason']})")
