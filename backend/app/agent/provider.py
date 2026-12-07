"""Configurable OpenAI-compatible and Ollama LLM provider adapter.

Keeps credentials strictly server-side. When no API key / Ollama URL is configured,
the agent transparently runs in Labeled Deterministic Demo Mode executing real SQL
against the synthetic SQLite warehouse.
"""
from __future__ import annotations

import json
from typing import Any
import httpx

from app.core.config import settings
from app.semantic.layer import semantic_prompt_context


class ProviderError(Exception):
    pass


def is_live_llm_configured() -> bool:
    return settings.execution_mode in {"llm_openai_compatible", "llm_ollama"}


async def generate_sql_with_llm(
    question: str,
    language: str,
    previous_sql: str | None = None,
    previous_error: str | None = None,
    context_hint: str | None = None,
) -> dict[str, Any]:
    """Request structured SQL plan JSON from OpenAI-compatible or Ollama endpoint."""
    mode = settings.execution_mode
    if mode == "demo_deterministic":
        raise ProviderError("No live LLM credentials configured.")

    schema_ctx = semantic_prompt_context()
    system_prompt = (
        "You are DataPilot AI, a strict SQLite analytical SQL generator for ParsKala Express.\n"
        "Respond ONLY with valid JSON: "
        '{"sql": "...", "title_en": "...", "title_fa": "...", "preferred_chart": "line|bar|row|donut|grouped_bar|kpi", '
        '"metrics_used": ["..."], "assumptions_en": ["..."], "assumptions_fa": ["..."]}.\n'
        "Rules: Output ONE read-only SELECT or WITH CTE query using ONLY the allowlisted tables/columns below. "
        "Always use exact column names from the schema; never use DDL/DML/PRAGMA/ATTACH or WITH RECURSIVE. "
        "Pre-aggregate returns by order_id before joining orders to avoid 1:N fan-out. "
        "Never invent numbers or columns.\n\n"
        f"{schema_ctx}"
    )

    user_content = f"Question ({language}): {question}"
    if context_hint:
        user_content += f"\n\nPrior conversation context:\n{context_hint}"
    if previous_sql and previous_error:
        user_content += f"\n\nPrevious SQL failed with error '{previous_error}':\n{previous_sql}\nFix the SQL."

    headers = {"Content-Type": "application/json"}
    if mode == "llm_openai_compatible":
        url = settings.llm_base_url.rstrip("/") + "/chat/completions"
        headers["Authorization"] = f"Bearer {settings.llm_api_key}"
        payload = {
            "model": settings.llm_model,
            "temperature": 0.0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
        }
    else:
        url = settings.ollama_base_url.rstrip("/") + "/api/chat"
        payload = {
            "model": settings.ollama_model,
            "stream": False,
            "options": {"temperature": 0.0},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
        }

    async with httpx.AsyncClient(timeout=25.0) as client:
        resp = await client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        body = resp.json()

    if mode == "llm_openai_compatible":
        content = body["choices"][0]["message"]["content"]
    else:
        content = body["message"]["content"]

    cleaned = content.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]
        if cleaned.endswith("```"):
            cleaned = cleaned.rsplit("```", 1)[0].strip()
    if not cleaned.startswith("{"):
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)
