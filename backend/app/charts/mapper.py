"""Deterministic SQL-grounded chart mapper and verifier.

Adapted in part from FastBI `web/charts.py` (MIT License, Copyright (c) 2026
Predictive Labs Ltd, upstream commit e663188c90026118a769788c4e7ca5098c915721)
for numeric coercion (`_num`) and bar/line/pie/row/number chart selection idioms.
Upgraded for DataPilot AI with Recharts-ready JSON ChartSpec, bilingual labels,
explicit units (IRT / % / orders), and strict value-grounding verification.
"""
from __future__ import annotations

from typing import Any
from app.core.api_models import ChartSeriesSpec, ChartSpec

PALETTE = ["#5B2CE0", "#7A74F6", "#0EA5E9", "#10B981", "#F59E0B", "#EC4899", "#6366F1", "#14B8A6"]

_COLUMN_META: dict[str, tuple[str, str, str]] = {
    "net_revenue_toman": ("Net Revenue", "درآمد خالص", "IRT"),
    "gross_revenue_toman": ("Gross Revenue", "درآمد ناخالص", "IRT"),
    "revenue_toman": ("Revenue", "درآمد", "IRT"),
    "revenue_delta_toman": ("MoM Change", "تغییر ماهانه", "IRT"),
    "prev_revenue_toman": ("Previous Month", "ماه قبل", "IRT"),
    "curr_revenue_toman": ("Current Month", "ماه جاری", "IRT"),
    "avg_order_value_toman": ("Average Order Value", "میانگین مبلغ سفارش", "IRT"),
    "refund_toman": ("Refund Amount", "مبلغ بازپرداخت", "IRT"),
    "delay_rate_pct": ("Delay Rate", "نرخ تاخیر", "%"),
    "return_rate_pct": ("Return Rate", "نرخ مرجوعی", "%"),
    "repeat_rate_pct": ("Repeat Purchase Rate", "نرخ خرید مجدد", "%"),
    "contribution_pct": ("Decline Share", "سهم از افت", "%"),
    "order_count": ("Order Volume", "تعداد سفارش", "orders"),
    "delivered_orders": ("Delivered Orders", "سفارش تحویل‌شده", "orders"),
    "delayed_orders": ("Delayed Orders", "سفارش دارای تاخیر", "orders"),
    "return_count": ("Return Count", "تعداد مرجوعی", "returns"),
    "avg_delay_hours": ("Avg Delay Hours", "میانگین تاخیر (ساعت)", "hours"),
    "active_customers": ("Active Customers", "مشتریان فعال", "customers"),
    "repeat_customers": ("Repeat Customers", "مشتریان با خرید مجدد", "customers"),
}


def _num(v: Any) -> Any:
    """Coerce numeric-looking values cleanly (adapted from FastBI web/charts.py)."""
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, (int, float)):
        return v
    try:
        return float(v)
    except (TypeError, ValueError):
        return v


def _is_numeric_col(rows: list[list[Any]], col_idx: int) -> bool:
    if not rows:
        return False
    seen_num = False
    for r in rows[:25]:
        val = r[col_idx]
        if val is None:
            continue
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            seen_num = True
        else:
            return False
    return seen_num


def _human_col_labels(col_name: str) -> tuple[str, str, str]:
    key = col_name.lower()
    if key in _COLUMN_META:
        return _COLUMN_META[key]
    pretty = col_name.replace("_", " ").title()
    unit = "IRT" if "toman" in key else ("%" if "pct" in key or "rate" in key else "")
    return (pretty, pretty, unit)


def verify_chart_grounding(chart: ChartSpec, columns: list[str], rows: list[list[Any]]) -> bool:
    """Verify every plotted point in ChartSpec.data strictly matches SQL result rows."""
    if len(chart.data) != len(rows):
        return False
    for idx, point in enumerate(chart.data):
        row = rows[idx]
        for s in chart.series:
            if s.key not in columns:
                return False
            ci = columns.index(s.key)
            if point.get(s.key) != _num(row[ci]):
                return False
    return True


def build_chart_spec(
    columns: list[str],
    rows: list[list[Any]],
    title_en: str,
    title_fa: str,
    preferred_type: str | None = None,
    x_col: str | None = None,
    y_cols: list[str] | None = None,
) -> ChartSpec | None:
    """Deterministically select and build a grounded ChartSpec from SQL results."""
    if not columns or not rows:
        return None

    # Determine x column (prefer non-numeric dimension column)
    if x_col and x_col in columns:
        xi = columns.index(x_col)
    else:
        non_num = [i for i in range(len(columns)) if not _is_numeric_col(rows, i)]
        xi = non_num[0] if non_num else 0
    x_key = columns[xi]

    # Determine numeric metric columns
    if y_cols:
        y_indices = [columns.index(c) for c in y_cols if c in columns and _is_numeric_col(rows, columns.index(c))]
    else:
        y_indices = [i for i in range(len(columns)) if i != xi and _is_numeric_col(rows, i)]
        # Exclude raw id columns if any leaked
        y_indices = [i for i in y_indices if not columns[i].lower().endswith("_id")]

    if not y_indices:
        # Single numeric aggregate row
        if len(rows) == 1 and _is_numeric_col(rows, 0):
            y_indices = [0]
        else:
            return None

    # Single-row result -> KPI summary card (no fake bar chart)
    if len(rows) == 1 and preferred_type in (None, "kpi"):
        chart_type = "kpi"
    elif preferred_type in {"line", "bar", "row", "donut", "grouped_bar"}:
        chart_type = preferred_type
    else:
        x_lower = x_key.lower()
        if any(tok in x_lower for tok in ("month", "date", "day", "week")):
            chart_type = "line"
        elif len(y_indices) >= 2:
            chart_type = "grouped_bar"
        elif len(rows) > 6 or any(len(str(r[xi])) > 18 for r in rows):
            chart_type = "row"
        else:
            chart_type = "bar"

    series: list[ChartSeriesSpec] = []
    for idx, yi in enumerate(y_indices[:3]):
        cname = columns[yi]
        len_en, len_fa, unit = _human_col_labels(cname)
        series.append(
            ChartSeriesSpec(
                key=cname,
                label_en=len_en,
                label_fa=len_fa,
                color=PALETTE[idx % len(PALETTE)],
                unit=unit,
            )
        )

    fa_x_key = x_key[:-3] + "_fa" if x_key.endswith("_en") and (x_key[:-3] + "_fa") in columns else None
    fa_xi = columns.index(fa_x_key) if fa_x_key else None

    data_points: list[dict[str, Any]] = []
    for r in rows:
        item: dict[str, Any] = {x_key: r[xi]}
        if fa_x_key is not None and fa_xi is not None:
            item[fa_x_key] = r[fa_xi]
        for s in series:
            ci = columns.index(s.key)
            item[s.key] = _num(r[ci])
        data_points.append(item)

    x_en, x_fa, _ = _human_col_labels(x_key)
    primary_unit = series[0].unit if series else ""

    spec = ChartSpec(
        chart_type=chart_type,  # type: ignore[arg-type]
        title_en=title_en,
        title_fa=title_fa,
        x_key=x_key,
        x_label_en=x_en,
        x_label_fa=x_fa,
        y_label_en=series[0].label_en if series else "",
        y_label_fa=series[0].label_fa if series else "",
        unit=primary_unit,
        series=series,
        data=data_points,
        grounded=True,
        grounding_note_en="100% SQL-grounded: every plotted value matches executed query rows.",
        grounding_note_fa="۱۰۰٪ مستند به خروجی واقعی SQL: تمامی مقادیر نمودار مستقیماً از سطرهای جدول نتیجه استخراج شده‌اند.",
    )
    spec.grounded = verify_chart_grounding(spec, columns, rows)
    return spec
