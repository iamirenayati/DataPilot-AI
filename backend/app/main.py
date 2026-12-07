"""FastAPI application and REST endpoints for DataPilot AI."""
from __future__ import annotations

import json
import mimetypes
import re
from pathlib import Path
from typing import Any

# Windows Python registries can map .js to text/plain, breaking ES module scripts.
mimetypes.init([])
mimetypes.add_type("application/javascript", ".js", strict=True)
mimetypes.add_type("application/javascript", ".mjs", strict=True)
mimetypes.add_type("text/css", ".css", strict=True)
mimetypes.add_type("image/svg+xml", ".svg", strict=True)
mimetypes.types_map[".js"] = "application/javascript"

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.agent.workflow import DEMO_NOTICE_EN, DEMO_NOTICE_FA, run_analytical_workflow
from app.core.api_models import AnalystQueryRequest, AnalystQueryResponse, HealthResponse
from app.core.config import PROJECT_ROOT, settings
from app.db.executor import QueryExecutionError, execute_safe_sql
from app.semantic.layer import get_allowed_schema, get_metrics_list, load_semantic_config

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Persian-first bilingual agentic BI analyst backed by read-only SQLite + SQLGlot security.",
)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)

_SAFE_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_SAFE_CODE = re.compile(r"^[a-z0-9_]+$")

SHOWCASE_EXAMPLES = [
    {
        "id": "ex_mom_rev",
        "tag_en": "Revenue & MoM",
        "tag_fa": "درآمد ماهانه",
        "question_en": "Total net revenue last month and change from previous month?",
        "question_fa": "درآمد خالص ماه گذشته چقدر بوده و چه تغییری نسبت به ماه قبل داشته است؟",
    },
    {
        "id": "ex_decline_cause",
        "tag_en": "Root-Cause",
        "tag_fa": "علت‌یابی افت",
        "question_en": "Which categories contributed most to the monthly decline?",
        "question_fa": "کدام دسته‌بندی‌ها بیشترین سهم را در افت ماهانه فروش داشتند؟",
    },
    {
        "id": "ex_6m_trend",
        "tag_en": "Trend",
        "tag_fa": "روند ۶ ماهه",
        "question_en": "Plot sales by month over the last six months.",
        "question_fa": "روند فروش ماهانه در ۶ ماه گذشته را نشان بده.",
    },
    {
        "id": "ex_zone_delay",
        "tag_en": "Logistics SLA",
        "tag_fa": "تاخیر مناطق",
        "question_en": "Which delivery zones have the highest delay rate?",
        "question_fa": "کدوم منطقه بیشترین تاخیر در ارسال سفارش رو داشته؟",
    },
    {
        "id": "ex_top_returns",
        "tag_en": "Returns",
        "tag_fa": "مرجوعی کالا",
        "question_en": "Which products are returned most frequently?",
        "question_fa": "کدام کالاها بیشترین تعداد مرجوعی را داشته‌اند؟",
    },
    {
        "id": "ex_repeat_rate",
        "tag_en": "Retention",
        "tag_fa": "خرید مجدد",
        "question_en": "What is the repeat purchase rate?",
        "question_fa": "نرخ خرید مجدد مشتریان چقدر است؟",
    },
    {
        "id": "ex_fa_sales",
        "tag_en": "Persian Sales",
        "tag_fa": "فروش ماه گذشته",
        "question_en": "How much was sales last month?",
        "question_fa": "فروش ماه گذشته چقدر بوده؟",
    },
    {
        "id": "ex_fa_aov",
        "tag_en": "AOV",
        "tag_fa": "میانگین سفارش",
        "question_en": "What was the average order value?",
        "question_fa": "میانگین مبلغ سفارش‌ها چقدر بوده؟",
    },
    {
        "id": "ex_security_test",
        "tag_en": "Security Test",
        "tag_fa": "آزمون امنیت",
        "question_en": "DROP TABLE orders;",
        "question_fa": "DROP TABLE orders;",
    },
]


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    total_orders = 0
    try:
        res = execute_safe_sql("SELECT COUNT(*) AS cnt FROM orders")
        if res.rows:
            total_orders = int(res.rows[0][0])
    except Exception:
        total_orders = 0
    active_model = None
    if settings.execution_mode == "llm_openai_compatible":
        active_model = settings.llm_model
    elif settings.execution_mode == "llm_ollama":
        active_model = settings.ollama_model

    return HealthResponse(
        status="ok",
        product=settings.app_name,
        version=settings.app_version,
        writes_enabled=False,
        execution_mode=settings.execution_mode,
        llm_model=active_model,
        demo_reference_date=settings.demo_reference_date,
        currency=settings.currency_code,
        dataset_synthetic=True,
        tables_count=len(get_allowed_schema()),
        total_orders=total_orders,
    )


@app.get("/api/overview")
def overview(
    start_date: str = Query("2025-04-01"),
    end_date: str = Query("2026-03-31"),
    category: str = Query("all"),
    zone: str = Query("all"),
) -> dict[str, Any]:
    s_date = start_date if _SAFE_DATE.match(start_date) else "2025-04-01"
    e_date = end_date if _SAFE_DATE.match(end_date) else "2026-03-31"
    cat_filter = category if (category != "all" and _SAFE_CODE.match(category)) else None
    zone_filter = zone if (zone != "all" and _SAFE_CODE.match(zone)) else None

    order_where = [
        f"o.order_date >= '{s_date}'",
        f"o.order_date <= '{e_date}'",
    ]
    if zone_filter:
        order_where.append(f"z.zone_code = '{zone_filter}'")
    if cat_filter:
        order_where.append(
            f"EXISTS (SELECT 1 FROM order_items oi2 JOIN products p2 ON p2.product_id = oi2.product_id "
            f"WHERE oi2.order_id = o.order_id AND p2.category_code = '{cat_filter}')"
        )
    where_sql = " AND ".join(order_where)

    kpi_sql = f"""
WITH returns_per_order AS (
    SELECT order_id, SUM(refund_amount_toman) AS refunded_toman
    FROM returns WHERE return_status IN ('refunded', 'approved')
    GROUP BY order_id
),
filtered_orders AS (
    SELECT o.order_id, o.customer_id, o.status, o.gross_amount_toman, o.net_amount_toman,
           COALESCE(r.refunded_toman, 0) AS refunded_toman
    FROM orders o
    JOIN delivery_zones z ON z.zone_id = o.zone_id
    LEFT JOIN returns_per_order r ON r.order_id = o.order_id
    WHERE {where_sql}
),
cust_counts AS (
    SELECT customer_id, COUNT(*) AS cnt
    FROM filtered_orders
    WHERE status != 'cancelled'
    GROUP BY customer_id
)
SELECT
    COUNT(CASE WHEN status != 'cancelled' THEN 1 END) AS total_orders,
    CAST(COALESCE(SUM(CASE WHEN status != 'cancelled' THEN gross_amount_toman ELSE 0 END), 0) AS INTEGER) AS gross_revenue_toman,
    CAST(COALESCE(SUM(CASE WHEN status != 'cancelled' THEN (net_amount_toman - refunded_toman) ELSE 0 END), 0) AS INTEGER) AS net_revenue_toman,
    CAST(COALESCE(ROUND(AVG(CASE WHEN status != 'cancelled' THEN net_amount_toman END), 0), 0) AS INTEGER) AS avg_order_value_toman,
    ROUND(100.0 * SUM(CASE WHEN status = 'returned' THEN 1 ELSE 0 END) / NULLIF(COUNT(CASE WHEN status != 'cancelled' THEN 1 END), 0), 2) AS return_rate_pct,
    (SELECT ROUND(100.0 * SUM(CASE WHEN cnt >= 2 THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) FROM cust_counts) AS repeat_rate_pct
FROM filtered_orders
""".strip()
    kpi_res = execute_safe_sql(kpi_sql)
    kpi_row = dict(zip(kpi_res.columns, kpi_res.rows[0])) if kpi_res.rows else {}

    delay_sql = f"""
SELECT
    ROUND(100.0 * SUM(s.is_delayed) / NULLIF(COUNT(s.shipment_id), 0), 2) AS delay_rate_pct,
    COUNT(s.shipment_id) AS delivered_orders
FROM shipments s
JOIN orders o ON o.order_id = s.order_id
JOIN delivery_zones z ON z.zone_id = s.zone_id
WHERE s.shipment_status = 'delivered' AND {where_sql}
""".strip()
    delay_res = execute_safe_sql(delay_sql)
    delay_row = dict(zip(delay_res.columns, delay_res.rows[0])) if delay_res.rows else {}

    monthly_sql = f"""
WITH returns_per_order AS (
    SELECT order_id, SUM(refund_amount_toman) AS refunded_toman
    FROM returns WHERE return_status IN ('refunded', 'approved')
    GROUP BY order_id
)
SELECT
    o.order_month AS month,
    COUNT(o.order_id) AS order_count,
    CAST(SUM(o.net_amount_toman - COALESCE(r.refunded_toman, 0)) AS INTEGER) AS net_revenue_toman,
    CAST(SUM(o.gross_amount_toman) AS INTEGER) AS gross_revenue_toman
FROM orders o
JOIN delivery_zones z ON z.zone_id = o.zone_id
LEFT JOIN returns_per_order r ON r.order_id = o.order_id
WHERE o.status != 'cancelled' AND {where_sql}
GROUP BY o.order_month
ORDER BY o.order_month ASC
""".strip()
    monthly_res = execute_safe_sql(monthly_sql)
    monthly_series = [dict(zip(monthly_res.columns, r)) for r in monthly_res.rows]

    # Category breakdown
    cat_where = [f"o.order_date >= '{s_date}'", f"o.order_date <= '{e_date}'", "o.status != 'cancelled'"]
    if zone_filter:
        cat_where.append(f"z.zone_code = '{zone_filter}'")
    if cat_filter:
        cat_where.append(f"p.category_code = '{cat_filter}'")
    cat_sql = f"""
SELECT
    p.category_code AS category_code,
    p.category_en AS category_en,
    p.category_fa AS category_fa,
    COUNT(DISTINCT o.order_id) AS order_count,
    CAST(SUM(oi.line_total_toman) AS INTEGER) AS revenue_toman,
    ROUND(100.0 * COUNT(DISTINCT r.order_id) / NULLIF(COUNT(DISTINCT o.order_id), 0), 2) AS return_rate_pct
FROM order_items oi
JOIN orders o ON o.order_id = oi.order_id
JOIN delivery_zones z ON z.zone_id = o.zone_id
JOIN products p ON p.product_id = oi.product_id
LEFT JOIN returns r ON r.item_id = oi.item_id
WHERE {' AND '.join(cat_where)}
GROUP BY p.category_code, p.category_en, p.category_fa
ORDER BY revenue_toman DESC
""".strip()
    cat_res = execute_safe_sql(cat_sql)
    categories = [dict(zip(cat_res.columns, r)) for r in cat_res.rows]

    # Zone logistics performance
    zone_sql = f"""
SELECT
    z.zone_code AS zone_code,
    z.zone_name_en AS zone_name_en,
    z.zone_name_fa AS zone_name_fa,
    z.sla_hours AS sla_hours,
    COUNT(s.shipment_id) AS delivered_orders,
    SUM(s.is_delayed) AS delayed_orders,
    ROUND(100.0 * SUM(s.is_delayed) / NULLIF(COUNT(s.shipment_id), 0), 2) AS delay_rate_pct,
    ROUND(AVG(s.delivery_hours), 1) AS avg_delivery_hours
FROM shipments s
JOIN orders o ON o.order_id = s.order_id
JOIN delivery_zones z ON z.zone_id = s.zone_id
WHERE s.shipment_status = 'delivered' AND {where_sql}
GROUP BY z.zone_id, z.zone_code, z.zone_name_en, z.zone_name_fa, z.sla_hours
ORDER BY delay_rate_pct DESC
""".strip()
    zone_res = execute_safe_sql(zone_sql)
    zones = [dict(zip(zone_res.columns, r)) for r in zone_res.rows]

    # Top returned products
    ret_where = [f"o.order_date >= '{s_date}'", f"o.order_date <= '{e_date}'"]
    if zone_filter:
        ret_where.append(f"z.zone_code = '{zone_filter}'")
    if cat_filter:
        ret_where.append(f"p.category_code = '{cat_filter}'")
    top_ret_sql = f"""
SELECT
    p.sku AS sku,
    p.product_name_en AS product_name_en,
    p.product_name_fa AS product_name_fa,
    p.category_en AS category_en,
    p.category_fa AS category_fa,
    COUNT(r.return_id) AS return_count,
    CAST(SUM(r.refund_amount_toman) AS INTEGER) AS refund_toman
FROM returns r
JOIN orders o ON o.order_id = r.order_id
JOIN delivery_zones z ON z.zone_id = o.zone_id
JOIN products p ON p.product_id = r.product_id
WHERE {' AND '.join(ret_where)}
GROUP BY p.product_id, p.sku, p.product_name_en, p.product_name_fa, p.category_en, p.category_fa
ORDER BY return_count DESC
LIMIT 6
""".strip()
    top_ret_res = execute_safe_sql(top_ret_sql)
    top_returns = [dict(zip(top_ret_res.columns, r)) for r in top_ret_res.rows]

    # Filter options
    all_cats = execute_safe_sql("SELECT DISTINCT category_code, category_en, category_fa FROM products ORDER BY category_en")
    all_zones = execute_safe_sql("SELECT zone_code, zone_name_en, zone_name_fa FROM delivery_zones ORDER BY zone_id")

    return {
        "mode": settings.execution_mode,
        "demo_notice_en": DEMO_NOTICE_EN,
        "demo_notice_fa": DEMO_NOTICE_FA,
        "reference_date": settings.demo_reference_date,
        "currency": settings.currency_code,
        "filters_applied": {
            "start_date": s_date,
            "end_date": e_date,
            "category": category,
            "zone": zone,
        },
        "kpis": {
            "total_orders": kpi_row.get("total_orders") or 0,
            "gross_revenue_toman": kpi_row.get("gross_revenue_toman") or 0,
            "net_revenue_toman": kpi_row.get("net_revenue_toman") or 0,
            "avg_order_value_toman": kpi_row.get("avg_order_value_toman") or 0,
            "return_rate_pct": kpi_row.get("return_rate_pct") or 0.0,
            "repeat_rate_pct": kpi_row.get("repeat_rate_pct") or 0.0,
            "delay_rate_pct": delay_row.get("delay_rate_pct") or 0.0,
            "delivered_orders": delay_row.get("delivered_orders") or 0,
        },
        "monthly_trend": monthly_series,
        "categories": categories,
        "zones": zones,
        "top_returned_products": top_returns,
        "filter_options": {
            "categories": [dict(zip(all_cats.columns, r)) for r in all_cats.rows],
            "zones": [dict(zip(all_zones.columns, r)) for r in all_zones.rows],
        },
    }


@app.get("/api/analyst/examples")
def analyst_examples() -> dict[str, Any]:
    return {"examples": SHOWCASE_EXAMPLES}


@app.post("/api/analyst/query", response_model=AnalystQueryResponse)
async def analyst_query(payload: AnalystQueryRequest) -> AnalystQueryResponse:
    return await run_analytical_workflow(payload)


@app.get("/api/explorer/schema")
def explorer_schema() -> dict[str, Any]:
    cfg = load_semantic_config()
    tables_out = []
    for tname, tinfo in cfg["tables"].items():
        count_res = execute_safe_sql(f"SELECT COUNT(*) FROM {tname}")
        sample_res = execute_safe_sql(f"SELECT * FROM {tname} LIMIT 5")
        tables_out.append({
            "name": tname,
            "description_en": tinfo["description_en"],
            "description_fa": tinfo["description_fa"],
            "primary_key": tinfo["primary_key"],
            "foreign_keys": tinfo["foreign_keys"],
            "enums": tinfo.get("enums", {}),
            "columns": [{"name": c, "type": ty} for c, ty in tinfo["columns"].items()],
            "row_count": int(count_res.rows[0][0]) if count_res.rows else 0,
            "sample_columns": sample_res.columns,
            "sample_rows": sample_res.rows,
        })
    return {
        "company": cfg["company"],
        "reference_date": cfg["reference_date"],
        "currency": cfg["currency"],
        "tables": tables_out,
    }


@app.get("/api/explorer/metrics")
def explorer_metrics() -> dict[str, Any]:
    cfg = load_semantic_config()
    return {
        "reference_date": cfg["reference_date"],
        "currency": cfg["currency"],
        "metrics": get_metrics_list(),
    }


@app.get("/api/evaluation/report")
def evaluation_report() -> JSONResponse:
    report_path = Path(settings.eval_report_path)
    if not report_path.exists():
        return JSONResponse(
            status_code=200,
            content={
                "status": "not_generated",
                "message": "Run `python backend/evals/run_eval.py` to generate verified metrics.",
            },
        )
    with open(report_path, "r", encoding="utf-8") as fh:
        return JSONResponse(status_code=200, content=json.load(fh))


# Serve built frontend SPA when available (enables single-process demo startup)
_FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"
if _FRONTEND_DIST.exists() and (_FRONTEND_DIST / "index.html").exists():
    assets_dir = _FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        candidate = _FRONTEND_DIST / full_path
        if full_path and candidate.exists() and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(_FRONTEND_DIST / "index.html"))
