"""Semantic layer loader exposing validated schema, KPIs, and prompt context."""
from __future__ import annotations

from functools import lru_cache
from typing import Any
import yaml

from app.core.config import settings


@lru_cache(maxsize=1)
def load_semantic_config() -> dict[str, Any]:
    with open(settings.metrics_path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def get_allowed_schema() -> dict[str, set[str]]:
    """Return {table_name: {col_name, ...}} allowlist from semantic config."""
    cfg = load_semantic_config()
    tables = cfg.get("tables", {})
    return {
        table_name: set(table_info.get("columns", {}).keys())
        for table_name, table_info in tables.items()
    }


def get_metrics_list() -> list[dict[str, Any]]:
    cfg = load_semantic_config()
    return list(cfg.get("metrics", {}).values())


def get_metric(metric_id: str) -> dict[str, Any] | None:
    cfg = load_semantic_config()
    return cfg.get("metrics", {}).get(metric_id)


def semantic_prompt_context() -> str:
    """Build compact grounded schema + KPI prompt context for LLM providers."""
    cfg = load_semantic_config()
    lines = [
        f"Company: {cfg['company']['name_en']} ({cfg['company']['name_fa']})",
        f"Reference Date: {cfg['reference_date']} | Date Span: {cfg['date_span']['start']} to {cfg['date_span']['end']}",
        f"Currency: {cfg['currency']['code']} ({cfg['currency']['unit_rule_en']})",
        "",
        "ALLOWED TABLES & COLUMNS (SQLite):",
    ]
    for tname, tinfo in cfg["tables"].items():
        cols = ", ".join(f"{c} [{ty}]" for c, ty in tinfo["columns"].items())
        fks = "; ".join(tinfo.get("foreign_keys", [])) or "none"
        enums = tinfo.get("enums", {})
        enum_str = "; ".join(f"{k}={v}" for k, v in enums.items())
        lines.append(f"- {tname}({cols}) | FKs: {fks}" + (f" | Enums: {enum_str}" if enum_str else ""))
    lines.append("")
    lines.append("SEMANTIC METRIC DEFINITIONS:")
    for mid, m in cfg["metrics"].items():
        lines.append(f"- {mid} ({m['unit']}): {m['formula_en']} | SQL hint: {m['sql_expression']}")
    return "\n".join(lines)
