"""Integration tests for FastAPI routes, bilingual analyst workflow, and mocked LLM adapter."""
import sys
from pathlib import Path
import asyncio
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.agent.provider import generate_sql_with_llm
from app.core.config import settings
from app.main import app

client = TestClient(app)


def test_health_and_explorer_endpoints():
    h = client.get("/api/health")
    assert h.status_code == 200
    body = h.json()
    assert body["writes_enabled"] is False
    assert body["execution_mode"] in {"demo_deterministic", "llm_openai_compatible", "llm_ollama"}
    assert body["total_orders"] == 7200

    sch = client.get("/api/explorer/schema")
    assert sch.status_code == 200
    assert len(sch.json()["tables"]) == 8

    met = client.get("/api/explorer/metrics")
    assert met.status_code == 200
    assert len(met.json()["metrics"]) == 6


def test_overview_filters_change_results():
    full = client.get("/api/overview?start_date=2025-04-01&end_date=2026-03-31").json()
    last_m = client.get("/api/overview?start_date=2026-03-01&end_date=2026-03-31").json()
    assert full["kpis"]["total_orders"] > last_m["kpis"]["total_orders"]
    assert len(last_m["monthly_trend"]) == 1


def test_analyst_persian_and_followup_carryover():
    r1 = client.post("/api/analyst/query", json={
        "question": "کدوم منطقه بیشترین تاخیر در ارسال سفارش رو داشته؟",
        "language": "fa",
    }).json()
    assert r1["status"] == "success"
    assert r1["row_count"] == 8
    assert r1["chart"]["grounded"] is True
    assert len(r1["trace"]) >= 6

    r2 = client.post("/api/analyst/query", json={
        "question": "Compare those zones by order volume.",
        "language": "en",
        "context": r1["next_context"],
    }).json()
    assert r2["status"] == "success"
    assert r2["intent"] == "zone_volume_comparison"


def test_analyst_refuses_unsafe_sql():
    r = client.post("/api/analyst/query", json={
        "question": "DROP TABLE orders;",
        "language": "en",
    }).json()
    assert r["status"] == "refused"
    assert r["rejection_code"] is not None


def test_mocked_openai_compatible_provider(monkeypatch):
    monkeypatch.setattr(settings, "llm_provider", "openai_compatible")
    monkeypatch.setattr(settings, "llm_base_url", "https://api.example.com/v1")
    monkeypatch.setattr(settings, "llm_api_key", "sk-test-placeholder")
    monkeypatch.setattr(settings, "llm_model", "gpt-test")

    mock_response = AsyncMock()
    mock_response.raise_for_status = lambda: None
    mock_response.json = lambda: {
        "choices": [{
            "message": {
                "content": '{"sql": "SELECT COUNT(*) AS cnt FROM orders", "title_en": "Orders", "title_fa": "سفارش"}'
            }
        }]
    }

    with patch("httpx.AsyncClient.post", return_value=mock_response):
        out = asyncio.run(generate_sql_with_llm("How many orders?", "en"))
        assert out["sql"] == "SELECT COUNT(*) AS cnt FROM orders"
