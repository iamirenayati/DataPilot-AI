"""Shared API schemas for DataPilot AI.

Adapted in part from FastBI `web/api_core.py` (MIT License, Copyright (c) 2026 Predictive Labs Ltd,
upstream commit e663188c90026118a769788c4e7ca5098c915721) for ErrorDetail, ErrorEnvelope,
PaginationMeta, and HealthResponse patterns. Extended for DataPilot AI bilingual BI workflows.
"""
from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    """Machine-readable API error (adapted from FastBI api_core.py)."""

    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class ErrorEnvelope(BaseModel):
    """Consistent error response envelope (adapted from FastBI api_core.py)."""

    error: ErrorDetail


class PaginationMeta(BaseModel):
    """Offset pagination metadata (adapted from FastBI api_core.py)."""

    total: int
    limit: int
    offset: int


class HealthResponse(BaseModel):
    """API health response (extended from FastBI api_core.py)."""

    status: str
    product: str
    version: str
    writes_enabled: bool
    execution_mode: str
    llm_model: str | None = None
    demo_reference_date: str
    currency: str
    dataset_synthetic: bool = True
    tables_count: int = 8
    total_orders: int = 0


class ChartSeriesSpec(BaseModel):
    key: str
    label_en: str
    label_fa: str
    color: str
    unit: str = ""


class ChartSpec(BaseModel):
    chart_type: Literal["kpi", "line", "bar", "row", "donut", "grouped_bar"]
    title_en: str
    title_fa: str
    x_key: str | None = None
    x_label_en: str = ""
    x_label_fa: str = ""
    y_label_en: str = ""
    y_label_fa: str = ""
    unit: str = ""
    series: list[ChartSeriesSpec] = Field(default_factory=list)
    data: list[dict[str, Any]] = Field(default_factory=list)
    grounded: bool = True
    grounding_note_en: str = ""
    grounding_note_fa: str = ""


class AgentStageEvent(BaseModel):
    stage: str
    label_en: str
    label_fa: str
    status: Literal["completed", "skipped", "refused", "clarification", "failed"]
    duration_ms: float
    summary_en: str
    summary_fa: str
    details: dict[str, Any] = Field(default_factory=dict)


class ClarificationOption(BaseModel):
    label_en: str
    label_fa: str
    query_en: str
    query_fa: str


class AnalystContext(BaseModel):
    last_intent: str | None = None
    last_metric: str | None = None
    last_dimension: str | None = None
    last_timeframe: str | None = None
    last_zones: list[str] = Field(default_factory=list)
    last_categories: list[str] = Field(default_factory=list)
    last_sql: str | None = None


class AnalystQueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1200)
    language: Literal["fa", "en"] = "fa"
    context: AnalystContext | None = None


class KPIHighlight(BaseModel):
    label_en: str
    label_fa: str
    value: float | int | str
    formatted_en: str
    formatted_fa: str
    unit: str = ""
    delta_pct: float | None = None


class AnalystQueryResponse(BaseModel):
    status: Literal["success", "clarification_needed", "refused", "unsupported", "error"]
    mode: str
    demo_notice_en: str
    demo_notice_fa: str
    question: str
    normalized_question: str
    intent: str
    answer_en: str
    answer_fa: str
    kpis: list[KPIHighlight] = Field(default_factory=list)
    sql: str | None = None
    tables_used: list[str] = Field(default_factory=list)
    metrics_used: list[str] = Field(default_factory=list)
    assumptions_en: list[str] = Field(default_factory=list)
    assumptions_fa: list[str] = Field(default_factory=list)
    causal_note_en: str | None = None
    causal_note_fa: str | None = None
    columns: list[str] = Field(default_factory=list)
    rows: list[list[Any]] = Field(default_factory=list)
    row_count: int = 0
    truncated: bool = False
    chart: ChartSpec | None = None
    followup_suggestions: list[ClarificationOption] = Field(default_factory=list)
    clarification_options: list[ClarificationOption] = Field(default_factory=list)
    rejection_code: str | None = None
    execution_ms: float = 0.0
    total_ms: float = 0.0
    trace: list[AgentStageEvent] = Field(default_factory=list)
    next_context: AnalystContext = Field(default_factory=AnalystContext)
