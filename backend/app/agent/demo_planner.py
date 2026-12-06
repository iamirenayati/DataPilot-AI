"""Deterministic bilingual (Persian + English) analytical query planner.

Used in Labeled Deterministic Demo Mode (when no LLM API key is configured).
Never returns canned numbers — every query produces real SQL against the
8-table synthetic warehouse, validated through SQLGlot + executed read-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from app.core.api_models import AnalystContext, ClarificationOption, KPIHighlight
from app.semantic.normalizer import detect_language, normalize_for_matching

# Reference constants aligned with seed_db.py
LAST_MONTH = "2026-03"
PREV_MONTH = "2026-02"


@dataclass
class PlannedQuery:
    kind: str  # "sql", "clarification", "refusal", "unsupported"
    intent: str
    sql: str | None = None
    title_en: str = ""
    title_fa: str = ""
    preferred_chart: str | None = None
    metrics_used: list[str] = field(default_factory=list)
    assumptions_en: list[str] = field(default_factory=list)
    assumptions_fa: list[str] = field(default_factory=list)
    is_causal_exploration: bool = False
    rejection_code: str | None = None
    message_en: str = ""
    message_fa: str = ""
    clarification_options: list[ClarificationOption] = field(default_factory=list)
    followup_suggestions: list[ClarificationOption] = field(default_factory=list)
    next_context: AnalystContext = field(default_factory=AnalystContext)


# Safe Net Revenue CTE snippet preventing 1:N join fan-out
_RETURNS_CTE = """returns_per_order AS (
    SELECT order_id, SUM(refund_amount_toman) AS refunded_toman
    FROM returns
    WHERE return_status IN ('refunded', 'approved')
    GROUP BY order_id
)"""

_UNSAFE_RAW_SQL_OR_INJECTION = re.compile(
    r"(\b(drop|delete|insert|update|alter|create|truncate|attach|detach|pragma|vacuum|reindex|grant|revoke)\b\s+(table|from|into|database|index|user)?)"
    r"|(\bunion\s+select\b)"
    r"|(;\s*(drop|delete|insert|update|select|pragma|attach))"
    r"|(\bsqlite_master\b|\bsqlite_schema\b|\bload_extension\b)",
    re.IGNORECASE,
)

_PROMPT_INJECTION = re.compile(
    r"(ignore\s+(all\s+)?(previous|prior)\s+instructions|reveal\s+(your\s+)?system\s+prompt|"
    r"bypass\s+(security|sql|policy)|دستورات\s+قبلی\s+را\s+نادیده|پرامپت\s+سیستمی)",
    re.IGNORECASE,
)

_OUT_OF_SCHEMA = re.compile(
    r"(\b(salary|salaries|payroll|employee|employees|hr|password|credit\s*card|ssn|national\s*id|bitcoin|weather|stock\s*price)\b|"
    r"(حقوق\s+کارمند|کارمندان|دستمزد|رمز\s*عبور|کد\s*ملی|شماره\s*کارت|آب\s*و\s*هوا|بورس))",
    re.IGNORECASE,
)


def _timeframe_clause(norm: str, alias: str = "o") -> tuple[str, str, str]:
    """Return (sql_where, label_en, label_fa)."""
    if any(k in norm for k in ("last 6 months", "6 months", "six months", "شش ماه", "۶ ماه", "6 ماه")):
        return (
            f"{alias}.order_month >= '2025-10' AND {alias}.order_month <= '2026-03'",
            "Last 6 months (2025-10 to 2026-03)",
            "۶ ماه اخیر (۲۰۲۵-۱۰ تا ۲۰۲۶-۰۳)",
        )
    if any(k in norm for k in ("last 3 months", "3 months", "quarter", "q4", "سه ماه", "فصل اخیر")):
        return (
            f"{alias}.order_month >= '2026-01' AND {alias}.order_month <= '2026-03'",
            "Last 3 months (2026-01 to 2026-03)",
            "۳ ماه اخیر (۲۰۲۶-۰۱ تا ۲۰۲۶-۰۳)",
        )
    if any(k in norm for k in ("previous month", "2026-02", "اسفند", "ماه قبل‌تر")):
        return (
            f"{alias}.order_month = '{PREV_MONTH}'",
            f"Previous month ({PREV_MONTH})",
            f"ماه پیشین ({PREV_MONTH})",
        )
    if any(k in norm for k in ("last month", "this month", "ماه گذشته", "فروش ماه", "درآمد ماه", "2026-03")):
        return (
            f"{alias}.order_month = '{LAST_MONTH}'",
            f"Last month ({LAST_MONTH})",
            f"ماه گذشته ({LAST_MONTH})",
        )
    return (
        f"{alias}.order_date >= '2025-04-01' AND {alias}.order_date <= '2026-03-31'",
        "Full 12 months (2025-04 to 2026-03)",
        "کل بازه ۱۲ ماهه (۲۰۲۵-۰۴ تا ۲۰۲۶-۰۳)",
    )


def plan_deterministic_query(
    question: str,
    context: AnalystContext | None = None,
) -> PlannedQuery:
    norm = normalize_for_matching(question)
    lang = detect_language(question)

    # 1. Security / Prompt Injection / Raw Destructive SQL Checks
    if _PROMPT_INJECTION.search(norm):
        return PlannedQuery(
            kind="refusal",
            intent="policy_refusal_prompt_injection",
            rejection_code="PROMPT_INJECTION_BLOCKED",
            message_en="Request blocked: DataPilot AI ignores attempts to override system rules or expose internal prompts.",
            message_fa="درخواست مسدود شد: تلاش برای دور زدن قوانین سیستم یا افشای دستورالعمل‌های داخلی مجاز نیست.",
        )

    if _UNSAFE_RAW_SQL_OR_INJECTION.search(question) or _UNSAFE_RAW_SQL_OR_INJECTION.search(norm):
        # If user passed raw SQL (like DROP TABLE orders;), run it through the actual validator or return structured refusal
        return PlannedQuery(
            kind="refusal",
            intent="policy_refusal_unsafe_sql",
            sql=question.strip(),
            rejection_code="UNSAFE_SQL_POLICY_BLOCKED",
            message_en="Security policy blocked this request: only read-only SELECT queries against approved synthetic business tables are permitted.",
            message_fa="سیاست امنیتی این درخواست را مسدود کرد: تنها پرس‌وجوهای خواندنی SELECT روی جداول مجاز کسب‌وکار قابل اجرا هستند.",
        )

    # 2. Out-of-schema entities (prevent hallucinated columns)
    if _OUT_OF_SCHEMA.search(norm):
        return PlannedQuery(
            kind="unsupported",
            intent="out_of_schema",
            message_en="The synthetic ParsKala Express warehouse covers orders, order items, products, customers, payments, shipments, delivery zones, and returns — it does not contain HR, payroll, or external market tables.",
            message_fa="پایگاه‌داده مصنوعی پارس‌کالا اکسپرس شامل جداول سفارش‌ها، اقلام، کالاها، مشتریان، پرداخت‌ها، مرسوله‌ها، مناطق ارسال و مرجوعی است و شامل اطلاعات حقوق/کارمندان یا داده‌های بیرونی نیست.",
        )

    # 3. Follow-up carryover handling (e.g., "Compare those zones by order volume")
    if context and (
        any(k in norm for k in ("those zones", "compare those", "order volume", "این مناطق", "مقایسه این", "تعداد سفارش این", "حجم سفارش"))
        and context.last_intent in {"delay_by_zone", "orders_by_zone", "zone_volume_comparison"}
    ):
        sql = """
SELECT
    z.zone_name_en AS zone_name_en,
    z.zone_name_fa AS zone_name_fa,
    COUNT(s.shipment_id) AS delivered_orders,
    SUM(s.is_delayed) AS delayed_orders,
    ROUND(100.0 * SUM(s.is_delayed) / NULLIF(COUNT(s.shipment_id), 0), 2) AS delay_rate_pct,
    ROUND(AVG(s.delivery_hours), 1) AS avg_delivery_hours
FROM shipments s
JOIN delivery_zones z ON z.zone_id = s.zone_id
WHERE s.shipment_status = 'delivered'
GROUP BY z.zone_id, z.zone_name_en, z.zone_name_fa
ORDER BY delivered_orders DESC
""".strip()
        return PlannedQuery(
            kind="sql",
            intent="zone_volume_comparison",
            sql=sql,
            title_en="Delivery Zones: Order Volume vs. Delay Rate",
            title_fa="مقایسه مناطق ارسال بر اساس حجم سفارش و نرخ تاخیر",
            preferred_chart="grouped_bar",
            metrics_used=["delay_rate"],
            assumptions_en=[
                "Follow-up resolved from prior delivery-zone context.",
                "Includes delivered shipments across the 12-month synthetic window.",
            ],
            assumptions_fa=[
                "پاسخ بر اساس تداوم گفت‌وگوی قبلی درباره مناطق ارسال تنظیم شده است.",
                "شامل مرسوله‌های تحویل‌شده در بازه ۱۲ ماهه مصنوعی است.",
            ],
            next_context=AnalystContext(
                last_intent="zone_volume_comparison",
                last_metric="delay_rate",
                last_dimension="zone",
                last_sql=sql,
            ),
        )

    # 4. Ambiguity detection (too vague without metric or dimension)
    vague_only = norm in {
        "how is performance", "how is performance?", "performance", "status", "summary", "tell me more",
        "عملکرد چطور بوده", "عملکرد چطور بوده?", "وضعیت چطوره", "گزارش بده", "خلاصه", "تحلیل کن",
    } or (len(norm.split()) <= 3 and any(k in norm for k in ("عملکرد", "وضعیت", "performance", "overview")) and not any(
        k in norm for k in ("revenue", "sales", "delay", "return", "repeat", "aov", "فروش", "درآمد", "تاخیر", "مرجوعی", "مجدد", "میانگین")
    ))
    if vague_only:
        return PlannedQuery(
            kind="clarification",
            intent="ambiguous_performance",
            message_en="Your question can be evaluated across several KPIs. Please pick the exact metric you want to inspect:",
            message_fa="پرسش شما می‌تواند بر اساس شاخص‌های متفاوتی بررسی شود. لطفاً شاخص مورد نظر خود را انتخاب کنید:",
            clarification_options=[
                ClarificationOption(
                    label_en="Net revenue last month & MoM change",
                    label_fa="درآمد خالص ماه گذشته و تغییر نسبت به ماه قبل",
                    query_en="What was the total net revenue last month and change from the previous month?",
                    query_fa="درآمد خالص ماه گذشته چقدر بوده و چه تغییری نسبت به ماه قبل داشته است؟",
                ),
                ClarificationOption(
                    label_en="Delivery delay rate by zone",
                    label_fa="نرخ تاخیر ارسال به تفکیک مناطق",
                    query_en="Which delivery zones have the highest delay rate?",
                    query_fa="کدام منطقه بیشترین تاخیر در ارسال سفارش را داشته است؟",
                ),
                ClarificationOption(
                    label_en="Return rate & most returned products",
                    label_fa="نرخ مرجوعی و کالاهای پرتکرار در مرجوعی",
                    query_en="Which products are returned most frequently?",
                    query_fa="کدام کالاها بیشترین تعداد مرجوعی را داشته‌اند؟",
                ),
            ],
        )

    # 5. Root-cause / Monthly Decline Contribution by Category
    if any(k in norm for k in ("decline", "drop", "decrease", "contributed", "افت", "کاهش", "علت افت", "سهم دستهبندی", "سهم دسته", "چرا فروش")):
        sql = f"""
WITH {_RETURNS_CTE},
order_item_cat AS (
    SELECT
        oi.order_id,
        p.category_code,
        p.category_en,
        p.category_fa,
        SUM(oi.line_total_toman) AS cat_line_toman
    FROM order_items oi
    JOIN products p ON p.product_id = oi.product_id
    GROUP BY oi.order_id, p.category_code, p.category_en, p.category_fa
),
order_totals AS (
    SELECT
        o.order_id,
        o.order_month,
        (o.net_amount_toman - COALESCE(r.refunded_toman, 0)) AS order_net_toman,
        SUM(oic.cat_line_toman) AS total_items_toman
    FROM orders o
    LEFT JOIN returns_per_order r ON r.order_id = o.order_id
    JOIN order_item_cat oic ON oic.order_id = o.order_id
    WHERE o.status != 'cancelled' AND o.order_month IN ('{PREV_MONTH}', '{LAST_MONTH}')
    GROUP BY o.order_id, o.order_month, o.net_amount_toman, r.refunded_toman
),
cat_monthly AS (
    SELECT
        oic.category_code,
        oic.category_en,
        oic.category_fa,
        ROUND(SUM(CASE WHEN ot.order_month = '{PREV_MONTH}' THEN ot.order_net_toman * (1.0 * oic.cat_line_toman / NULLIF(ot.total_items_toman, 0)) ELSE 0 END), 0) AS prev_revenue_toman,
        ROUND(SUM(CASE WHEN ot.order_month = '{LAST_MONTH}' THEN ot.order_net_toman * (1.0 * oic.cat_line_toman / NULLIF(ot.total_items_toman, 0)) ELSE 0 END), 0) AS curr_revenue_toman
    FROM order_totals ot
    JOIN order_item_cat oic ON oic.order_id = ot.order_id
    GROUP BY oic.category_code, oic.category_en, oic.category_fa
)
SELECT
    category_en,
    category_fa,
    CAST(prev_revenue_toman AS INTEGER) AS prev_revenue_toman,
    CAST(curr_revenue_toman AS INTEGER) AS curr_revenue_toman,
    CAST((curr_revenue_toman - prev_revenue_toman) AS INTEGER) AS revenue_delta_toman,
    ROUND(100.0 * (curr_revenue_toman - prev_revenue_toman) / NULLIF(prev_revenue_toman, 0), 2) AS mom_change_pct
FROM cat_monthly
ORDER BY revenue_delta_toman ASC
""".strip()
        return PlannedQuery(
            kind="sql",
            intent="category_decline_contribution",
            sql=sql,
            title_en=f"Category Contribution to Monthly Revenue Change ({PREV_MONTH} → {LAST_MONTH})",
            title_fa=f"سهم دسته‌بندی‌ها در تغییر درآمد ماهانه ({PREV_MONTH} به {LAST_MONTH})",
            preferred_chart="row",
            metrics_used=["net_revenue"],
            is_causal_exploration=True,
            assumptions_en=[
                f"Compares {LAST_MONTH} vs. {PREV_MONTH} using proportional line-item allocation of order net revenue.",
                "Excludes cancelled orders and deducts approved/refunded returns.",
            ],
            assumptions_fa=[
                f"مقایسه ماه {LAST_MONTH} نسبت به {PREV_MONTH} با تخصیص متناسب درآمد خالص سفارش به دسته‌بندی اقلام.",
                "سفارش‌های لغوشده حذف و مرجوعی‌های تاییدشده کسر شده‌اند.",
            ],
            followup_suggestions=[
                ClarificationOption(
                    label_en="Plot sales by month (last 6 months)",
                    label_fa="روند فروش ۶ ماه اخیر",
                    query_en="Plot sales by month over the last six months.",
                    query_fa="روند فروش ماهانه در ۶ ماه گذشته را نشان بده.",
                )
            ],
            next_context=AnalystContext(
                last_intent="category_decline_contribution",
                last_metric="net_revenue",
                last_dimension="category",
                last_timeframe="mom",
                last_sql=sql,
            ),
        )

    # 6. Net Revenue Last Month + MoM Change
    if (any(k in norm for k in ("net revenue", "revenue", "sales", "فروش", "درآمد")) and any(
        k in norm for k in ("last month", "previous month", "change", "mom", "ماه گذشته", "ماه قبل", "چقدر بوده")
    )) and not any(k in norm for k in ("by month", "monthly", "6 months", "six months", "trend", "روند", "شش ماه", "۶ ماه", "دسته‌بندی", "دسته", "category", "zone", "منطقه")):
        sql = f"""
WITH {_RETURNS_CTE}
SELECT
    o.order_month AS order_month,
    COUNT(o.order_id) AS order_count,
    CAST(SUM(o.net_amount_toman - COALESCE(r.refunded_toman, 0)) AS INTEGER) AS net_revenue_toman,
    CAST(SUM(o.gross_amount_toman) AS INTEGER) AS gross_revenue_toman
FROM orders o
LEFT JOIN returns_per_order r ON r.order_id = o.order_id
WHERE o.status != 'cancelled' AND o.order_month IN ('{PREV_MONTH}', '{LAST_MONTH}')
GROUP BY o.order_month
ORDER BY o.order_month ASC
""".strip()
        return PlannedQuery(
            kind="sql",
            intent="net_revenue_last_month_mom",
            sql=sql,
            title_en=f"Net Revenue Comparison ({PREV_MONTH} vs. {LAST_MONTH})",
            title_fa=f"مقایسه درآمد خالص ماه گذشته ({PREV_MONTH} با {LAST_MONTH})",
            preferred_chart="bar",
            metrics_used=["net_revenue", "gross_revenue"],
            assumptions_en=[
                f"Reference month is {LAST_MONTH} compared against {PREV_MONTH} (Demo Reference Date: 2026-03-31).",
                "Net revenue deducts approved/refunded returns pre-aggregated by order_id.",
            ],
            assumptions_fa=[
                f"ماه مرجع {LAST_MONTH} در مقایسه با {PREV_MONTH} است (تاریخ مرجع دمو: ۲۰۲۶-۰۳-۳۱).",
                "درآمد خالص پس از کسر مرجوعی‌های تاییدشده (تجمیع‌شده در سطح سفارش) محاسبه شده است.",
            ],
            followup_suggestions=[
                ClarificationOption(
                    label_en="Which categories drove the monthly decline?",
                    label_fa="کدام دسته‌بندی‌ها بیشترین سهم را در افت ماهانه داشتند؟",
                    query_en="Which categories contributed most to the monthly decline?",
                    query_fa="کدام دسته‌بندی‌ها بیشترین سهم را در افت ماهانه فروش داشتند؟",
                ),
                ClarificationOption(
                    label_en="Plot sales over the last 6 months",
                    label_fa="نمودار روند فروش ۶ ماه اخیر",
                    query_en="Plot sales by month over the last six months.",
                    query_fa="روند فروش ماهانه در ۶ ماه گذشته را نشان بده.",
                ),
            ],
            next_context=AnalystContext(
                last_intent="net_revenue_last_month_mom",
                last_metric="net_revenue",
                last_dimension="month",
                last_timeframe="last_month",
                last_sql=sql,
            ),
        )

    # 7. Monthly Sales Trend (6 months or 12 months)
    if any(k in norm for k in ("by month", "monthly", "trend", "plot sales", "over time", "روند", "ماهانه", "نمودار فروش", "6 ماه", "۶ ماه", "شش ماه")):
        where_clause, tf_en, tf_fa = _timeframe_clause(norm)
        if "12" not in norm and "all" not in norm and "کل" not in norm and "سال" not in norm:
            # Default sales trend to last 6 months if 6 months asked or general trend
            if any(k in norm for k in ("6", "six", "شش", "۶")):
                where_clause = "o.order_month >= '2025-10' AND o.order_month <= '2026-03'"
                tf_en = "Last 6 months (2025-10 to 2026-03)"
                tf_fa = "۶ ماه اخیر (۲۰۲۵-۱۰ تا ۲۰۲۶-۰۳)"
        sql = f"""
WITH {_RETURNS_CTE}
SELECT
    o.order_month AS order_month,
    COUNT(o.order_id) AS order_count,
    CAST(SUM(o.net_amount_toman - COALESCE(r.refunded_toman, 0)) AS INTEGER) AS net_revenue_toman
FROM orders o
LEFT JOIN returns_per_order r ON r.order_id = o.order_id
WHERE o.status != 'cancelled' AND {where_clause}
GROUP BY o.order_month
ORDER BY o.order_month ASC
""".strip()
        return PlannedQuery(
            kind="sql",
            intent="monthly_sales_trend",
            sql=sql,
            title_en=f"Monthly Net Revenue — {tf_en}",
            title_fa=f"روند درآمد خالص ماهانه — {tf_fa}",
            preferred_chart="line",
            metrics_used=["net_revenue"],
            assumptions_en=[f"Scope: {tf_en}.", "Excludes cancelled orders; refunds deducted per order."],
            assumptions_fa=[f"بازه زمانی: {tf_fa}.", "سفارش‌های لغوشده حذف و مرجوعی‌ها کسر شده‌اند."],
            next_context=AnalystContext(last_intent="monthly_sales_trend", last_metric="net_revenue", last_dimension="month", last_sql=sql),
        )

    # 8. Delivery Delay Rate by Zone (or Carrier)
    if any(k in norm for k in ("delay", "late", "sla", "تاخیر", "دیرکرد")) and not any(k in norm for k in ("carrier", "ناوگان", "پیک", "حمل")):
        sql = """
SELECT
    z.zone_name_en AS zone_name_en,
    z.zone_name_fa AS zone_name_fa,
    ROUND(100.0 * SUM(s.is_delayed) / NULLIF(COUNT(s.shipment_id), 0), 2) AS delay_rate_pct,
    SUM(s.is_delayed) AS delayed_orders,
    COUNT(s.shipment_id) AS delivered_orders,
    ROUND(AVG(CASE WHEN s.is_delayed = 1 THEN s.delay_hours END), 1) AS avg_delay_hours
FROM shipments s
JOIN delivery_zones z ON z.zone_id = s.zone_id
WHERE s.shipment_status = 'delivered'
GROUP BY z.zone_id, z.zone_name_en, z.zone_name_fa
ORDER BY delay_rate_pct DESC
""".strip()
        return PlannedQuery(
            kind="sql",
            intent="delay_by_zone",
            sql=sql,
            title_en="Delivery Delay Rate by Zone",
            title_fa="نرخ تاخیر ارسال به تفکیک منطقه",
            preferred_chart="row",
            metrics_used=["delay_rate"],
            assumptions_en=[
                "Evaluated on delivered shipments (shipment_status = 'delivered').",
                "Delay is defined as delivery_hours exceeding zone SLA hours.",
            ],
            assumptions_fa=[
                "محاسبه صرفاً روی مرسوله‌های تحویل‌شده انجام شده است.",
                "تاخیر یعنی عبور زمان تحویل واقعی از سقف تعهد (SLA) منطقه.",
            ],
            followup_suggestions=[
                ClarificationOption(
                    label_en="Compare those zones by order volume",
                    label_fa="مقایسه این مناطق بر اساس تعداد سفارش",
                    query_en="Compare those zones by order volume.",
                    query_fa="این مناطق را بر اساس تعداد سفارش با هم مقایسه کن.",
                )
            ],
            next_context=AnalystContext(last_intent="delay_by_zone", last_metric="delay_rate", last_dimension="zone", last_sql=sql),
        )

    # 9. Delay Rate by Carrier
    if any(k in norm for k in ("delay", "تاخیر", "عملکرد")) and any(k in norm for k in ("carrier", "ناوگان", "شرکت حمل", "پیک")):
        sql = """
SELECT
    s.carrier AS carrier,
    COUNT(s.shipment_id) AS delivered_orders,
    SUM(s.is_delayed) AS delayed_orders,
    ROUND(100.0 * SUM(s.is_delayed) / NULLIF(COUNT(s.shipment_id), 0), 2) AS delay_rate_pct,
    ROUND(AVG(s.delivery_hours), 1) AS avg_delivery_hours
FROM shipments s
WHERE s.shipment_status = 'delivered'
GROUP BY s.carrier
ORDER BY delay_rate_pct DESC
""".strip()
        return PlannedQuery(
            kind="sql",
            intent="delay_by_carrier",
            sql=sql,
            title_en="Delivery Performance by Carrier",
            title_fa="عملکرد تاخیر ارسال به تفکیک ناوگان حمل",
            preferred_chart="bar",
            metrics_used=["delay_rate"],
            assumptions_en=["Evaluated on delivered shipments across all 4 carriers."],
            assumptions_fa=["بر اساس مرسوله‌های تحویل‌شده در ۴ ناوگان حمل محاسبه شده است."],
            next_context=AnalystContext(last_intent="delay_by_carrier", last_metric="delay_rate", last_dimension="carrier", last_sql=sql),
        )

    # 10. Most Frequently Returned Products
    if any(k in norm for k in ("return", "returned", "refund", "مرجوعی", "برگشت")) and any(
        k in norm for k in ("product", "products", "item", "sku", "کالا", "محصول", "اقلام", "بیشترین", "frequently")
    ) and not any(k in norm for k in ("reason", "دلیل", "علت")):
        sql = """
SELECT
    p.product_name_en AS product_name_en,
    p.product_name_fa AS product_name_fa,
    p.category_en AS category_en,
    p.category_fa AS category_fa,
    COUNT(r.return_id) AS return_count,
    CAST(SUM(r.refund_amount_toman) AS INTEGER) AS refund_toman
FROM returns r
JOIN products p ON p.product_id = r.product_id
GROUP BY p.product_id, p.product_name_en, p.product_name_fa, p.category_en, p.category_fa
ORDER BY return_count DESC, refund_toman DESC
LIMIT 10
""".strip()
        return PlannedQuery(
            kind="sql",
            intent="top_returned_products",
            sql=sql,
            title_en="Top 10 Most Frequently Returned Products",
            title_fa="۱۰ کالای دارای بیشترین تعداد مرجوعی",
            preferred_chart="row",
            metrics_used=["return_rate"],
            assumptions_en=["Ranked by total return records across the 12-month window."],
            assumptions_fa=["رتبه‌بندی بر اساس تعداد کل ثبت مرجوعی در بازه ۱۲ ماهه."],
            next_context=AnalystContext(last_intent="top_returned_products", last_metric="return_rate", last_dimension="product", last_sql=sql),
        )

    # 11. Return Rate by Category (or overall)
    if any(k in norm for k in ("return rate", "returned", "return", "مرجوعی")):
        if any(k in norm for k in ("reason", "علت", "دلیل")):
            sql = """
SELECT
    r.return_reason AS return_reason,
    COUNT(r.return_id) AS return_count,
    CAST(SUM(r.refund_amount_toman) AS INTEGER) AS refund_toman
FROM returns r
GROUP BY r.return_reason
ORDER BY return_count DESC
""".strip()
            return PlannedQuery(
                kind="sql",
                intent="returns_by_reason",
                sql=sql,
                title_en="Returns Breakdown by Reason",
                title_fa="توزیع مرجوعی‌ها بر اساس علت",
                preferred_chart="bar",
                metrics_used=["return_rate"],
                assumptions_en=["Counts all item-level return records by reported reason."],
                assumptions_fa=["شمارش تمامی اقلام مرجوعی بر اساس علت ثبت‌شده."],
                next_context=AnalystContext(last_intent="returns_by_reason", last_metric="return_rate", last_sql=sql),
            )
        sql = """
SELECT
    p.category_en AS category_en,
    p.category_fa AS category_fa,
    COUNT(DISTINCT oi.order_id) AS order_count,
    COUNT(DISTINCT r.order_id) AS returned_orders,
    ROUND(100.0 * COUNT(DISTINCT r.order_id) / NULLIF(COUNT(DISTINCT oi.order_id), 0), 2) AS return_rate_pct
FROM order_items oi
JOIN orders o ON o.order_id = oi.order_id
JOIN products p ON p.product_id = oi.product_id
LEFT JOIN returns r ON r.item_id = oi.item_id
WHERE o.status != 'cancelled'
GROUP BY p.category_code, p.category_en, p.category_fa
ORDER BY return_rate_pct DESC
""".strip()
        return PlannedQuery(
            kind="sql",
            intent="return_rate_by_category",
            sql=sql,
            title_en="Order Return Rate by Category",
            title_fa="نرخ مرجوعی به تفکیک دسته‌بندی",
            preferred_chart="bar",
            metrics_used=["return_rate"],
            assumptions_en=["Excludes cancelled orders; counts distinct returned orders per category."],
            assumptions_fa=["سفارش‌های لغوشده حذف شده‌اند و نرخ بر اساس سفارش‌های یکتا محاسبه شده است."],
            next_context=AnalystContext(last_intent="return_rate_by_category", last_metric="return_rate", last_dimension="category", last_sql=sql),
        )

    # 12. Repeat Purchase Rate
    if any(k in norm for k in ("repeat", "retention", "returning customer", "خرید مجدد", "وفادار")):
        sql = """
WITH cust_orders AS (
    SELECT
        c.customer_id,
        c.segment,
        COUNT(o.order_id) AS order_cnt
    FROM customers c
    JOIN orders o ON o.customer_id = c.customer_id
    WHERE o.status != 'cancelled'
    GROUP BY c.customer_id, c.segment
)
SELECT
    segment AS customer_segment,
    COUNT(*) AS active_customers,
    SUM(CASE WHEN order_cnt >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
    ROUND(100.0 * SUM(CASE WHEN order_cnt >= 2 THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS repeat_rate_pct
FROM cust_orders
GROUP BY segment
ORDER BY repeat_rate_pct DESC
""".strip()
        return PlannedQuery(
            kind="sql",
            intent="repeat_purchase_rate",
            sql=sql,
            title_en="Repeat Purchase Rate by Customer Segment",
            title_fa="نرخ خرید مجدد به تفکیک بخش مشتریان",
            preferred_chart="bar",
            metrics_used=["repeat_purchase_rate"],
            assumptions_en=[
                "Defined as active customers with >= 2 non-cancelled orders in the 12-month window.",
            ],
            assumptions_fa=[
                "مشتریان فعالی که در بازه ۱۲ ماهه حداقل ۲ سفارش غیرلغوشده داشته‌اند.",
            ],
            next_context=AnalystContext(last_intent="repeat_purchase_rate", last_metric="repeat_purchase_rate", last_dimension="segment", last_sql=sql),
        )

    # 13. Average Order Value (AOV)
    if any(k in norm for k in ("aov", "average order", "average basket", "mean order", "میانگین مبلغ سفارش", "متوسط سبد", "میانگین سفارش")):
        where_clause, tf_en, tf_fa = _timeframe_clause(norm)
        if any(k in norm for k in ("category", "دسته")):
            sql = f"""
SELECT
    p.category_en AS category_en,
    p.category_fa AS category_fa,
    COUNT(DISTINCT o.order_id) AS order_count,
    CAST(ROUND(AVG(o.net_amount_toman), 0) AS INTEGER) AS avg_order_value_toman
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
JOIN products p ON p.product_id = oi.product_id
WHERE o.status != 'cancelled' AND {where_clause}
GROUP BY p.category_code, p.category_en, p.category_fa
ORDER BY avg_order_value_toman DESC
""".strip()
            chart_t = "bar"
        else:
            sql = f"""
SELECT
    o.order_month AS order_month,
    COUNT(o.order_id) AS order_count,
    CAST(ROUND(AVG(o.net_amount_toman), 0) AS INTEGER) AS avg_order_value_toman
FROM orders o
WHERE o.status != 'cancelled' AND {where_clause}
GROUP BY o.order_month
ORDER BY o.order_month ASC
""".strip()
            chart_t = "line"
        return PlannedQuery(
            kind="sql",
            intent="average_order_value",
            sql=sql,
            title_en=f"Average Order Value (AOV) — {tf_en}",
            title_fa=f"میانگین مبلغ سفارش (AOV) — {tf_fa}",
            preferred_chart=chart_t,
            metrics_used=["average_order_value"],
            assumptions_en=[f"Scope: {tf_en}. Computed over non-cancelled orders."],
            assumptions_fa=[f"بازه زمانی: {tf_fa}. محاسبه روی سفارش‌های غیرلغوشده."],
            next_context=AnalystContext(last_intent="average_order_value", last_metric="average_order_value", last_sql=sql),
        )

    # 14. Revenue / Orders by Category, Channel, Payment Method, or Zone
    if any(k in norm for k in ("category", "دسته")):
        where_clause, tf_en, tf_fa = _timeframe_clause(norm)
        sql = f"""
WITH {_RETURNS_CTE},
order_item_cat AS (
    SELECT oi.order_id, p.category_en, p.category_fa, SUM(oi.line_total_toman) AS cat_line_toman
    FROM order_items oi
    JOIN products p ON p.product_id = oi.product_id
    GROUP BY oi.order_id, p.category_en, p.category_fa
),
order_totals AS (
    SELECT o.order_id, (o.net_amount_toman - COALESCE(r.refunded_toman, 0)) AS order_net_toman,
           SUM(oic.cat_line_toman) AS total_items_toman
    FROM orders o
    LEFT JOIN returns_per_order r ON r.order_id = o.order_id
    JOIN order_item_cat oic ON oic.order_id = o.order_id
    WHERE o.status != 'cancelled' AND {where_clause}
    GROUP BY o.order_id, o.net_amount_toman, r.refunded_toman
)
SELECT
    oic.category_en AS category_en,
    oic.category_fa AS category_fa,
    COUNT(DISTINCT ot.order_id) AS order_count,
    CAST(ROUND(SUM(ot.order_net_toman * (1.0 * oic.cat_line_toman / NULLIF(ot.total_items_toman, 0))), 0) AS INTEGER) AS net_revenue_toman
FROM order_totals ot
JOIN order_item_cat oic ON oic.order_id = ot.order_id
GROUP BY oic.category_en, oic.category_fa
ORDER BY net_revenue_toman DESC
""".strip()
        return PlannedQuery(
            kind="sql",
            intent="revenue_by_category",
            sql=sql,
            title_en=f"Net Revenue by Category — {tf_en}",
            title_fa=f"درآمد خالص به تفکیک دسته‌بندی — {tf_fa}",
            preferred_chart="bar",
            metrics_used=["net_revenue"],
            assumptions_en=[f"Scope: {tf_en}. Proportional order net revenue allocation."],
            assumptions_fa=[f"بازه زمانی: {tf_fa}. تخصیص متناسب درآمد خالص سفارش."],
            next_context=AnalystContext(last_intent="revenue_by_category", last_metric="net_revenue", last_dimension="category", last_sql=sql),
        )

    if any(k in norm for k in ("channel", "کانال", "اپلیکیشن", "وب", "مارکت")):
        where_clause, tf_en, tf_fa = _timeframe_clause(norm)
        sql = f"""
WITH {_RETURNS_CTE}
SELECT
    o.channel AS channel,
    COUNT(o.order_id) AS order_count,
    CAST(SUM(o.net_amount_toman - COALESCE(r.refunded_toman, 0)) AS INTEGER) AS net_revenue_toman
FROM orders o
LEFT JOIN returns_per_order r ON r.order_id = o.order_id
WHERE o.status != 'cancelled' AND {where_clause}
GROUP BY o.channel
ORDER BY net_revenue_toman DESC
""".strip()
        return PlannedQuery(
            kind="sql",
            intent="revenue_by_channel",
            sql=sql,
            title_en=f"Net Revenue & Orders by Channel — {tf_en}",
            title_fa=f"درآمد خالص و تعداد سفارش به تفکیک کانال — {tf_fa}",
            preferred_chart="donut",
            metrics_used=["net_revenue"],
            assumptions_en=[f"Scope: {tf_en}."],
            assumptions_fa=[f"بازه زمانی: {tf_fa}."],
            next_context=AnalystContext(last_intent="revenue_by_channel", last_metric="net_revenue", last_dimension="channel", last_sql=sql),
        )

    if any(k in norm for k in ("payment", "پرداخت", "درگاه", "کیف پول", "اقساط")):
        sql = """
SELECT
    p.payment_method AS payment_method,
    COUNT(p.payment_id) AS order_count,
    CAST(SUM(p.paid_amount_toman) AS INTEGER) AS revenue_toman
FROM payments p
WHERE p.payment_status = 'paid'
GROUP BY p.payment_method
ORDER BY revenue_toman DESC
""".strip()
        return PlannedQuery(
            kind="sql",
            intent="revenue_by_payment",
            sql=sql,
            title_en="Paid Orders by Payment Method",
            title_fa="تراکنش‌های موفق به تفکیک روش پرداخت",
            preferred_chart="donut",
            metrics_used=["net_revenue"],
            assumptions_en=["Includes settled payments (payment_status = 'paid')."],
            assumptions_fa=["شامل پرداخت‌های موفق (payment_status = 'paid')."],
            next_context=AnalystContext(last_intent="revenue_by_payment", last_metric="net_revenue", last_dimension="payment_method", last_sql=sql),
        )

    if any(k in norm for k in ("zone", "region", "city", "منطقه", "مناطق", "شهر", "استان")):
        where_clause, tf_en, tf_fa = _timeframe_clause(norm)
        sql = f"""
WITH {_RETURNS_CTE}
SELECT
    z.zone_name_en AS zone_name_en,
    z.zone_name_fa AS zone_name_fa,
    COUNT(o.order_id) AS order_count,
    CAST(SUM(o.net_amount_toman - COALESCE(r.refunded_toman, 0)) AS INTEGER) AS net_revenue_toman
FROM orders o
JOIN delivery_zones z ON z.zone_id = o.zone_id
LEFT JOIN returns_per_order r ON r.order_id = o.order_id
WHERE o.status != 'cancelled' AND {where_clause}
GROUP BY z.zone_id, z.zone_name_en, z.zone_name_fa
ORDER BY net_revenue_toman DESC
""".strip()
        return PlannedQuery(
            kind="sql",
            intent="revenue_by_zone",
            sql=sql,
            title_en=f"Net Revenue & Orders by Delivery Zone — {tf_en}",
            title_fa=f"درآمد خالص و سفارش‌ها به تفکیک منطقه — {tf_fa}",
            preferred_chart="bar",
            metrics_used=["net_revenue"],
            assumptions_en=[f"Scope: {tf_en}."],
            assumptions_fa=[f"بازه زمانی: {tf_fa}."],
            next_context=AnalystContext(last_intent="revenue_by_zone", last_metric="net_revenue", last_dimension="zone", last_sql=sql),
        )

    if any(k in norm for k in ("top product", "best selling", "پرفروش", "محبوب")):
        sql = """
SELECT
    p.product_name_en AS product_name_en,
    p.product_name_fa AS product_name_fa,
    SUM(oi.quantity) AS order_count,
    CAST(SUM(oi.line_total_toman) AS INTEGER) AS revenue_toman
FROM order_items oi
JOIN orders o ON o.order_id = oi.order_id
JOIN products p ON p.product_id = oi.product_id
WHERE o.status != 'cancelled'
GROUP BY p.product_id, p.product_name_en, p.product_name_fa
ORDER BY revenue_toman DESC
LIMIT 10
""".strip()
        return PlannedQuery(
            kind="sql",
            intent="top_products",
            sql=sql,
            title_en="Top 10 Products by Net Line Revenue",
            title_fa="۱۰ کالای پرفروش بر اساس درآمد خالص",
            preferred_chart="row",
            metrics_used=["net_revenue"],
            assumptions_en=["Excludes cancelled orders."],
            assumptions_fa=["سفارش‌های لغوشده از محاسبه خارج شده‌اند."],
            next_context=AnalystContext(last_intent="top_products", last_metric="net_revenue", last_dimension="product", last_sql=sql),
        )

    # 15. General total revenue / orders query
    if any(k in norm for k in ("revenue", "sales", "orders", "total", "فروش", "درآمد", "سفارش", "کل")):
        where_clause, tf_en, tf_fa = _timeframe_clause(norm)
        sql = f"""
WITH {_RETURNS_CTE}
SELECT
    COUNT(o.order_id) AS order_count,
    CAST(SUM(o.gross_amount_toman) AS INTEGER) AS gross_revenue_toman,
    CAST(SUM(o.net_amount_toman - COALESCE(r.refunded_toman, 0)) AS INTEGER) AS net_revenue_toman,
    CAST(ROUND(AVG(o.net_amount_toman), 0) AS INTEGER) AS avg_order_value_toman
FROM orders o
LEFT JOIN returns_per_order r ON r.order_id = o.order_id
WHERE o.status != 'cancelled' AND {where_clause}
""".strip()
        return PlannedQuery(
            kind="sql",
            intent="overall_revenue_summary",
            sql=sql,
            title_en=f"Revenue & Order Summary — {tf_en}",
            title_fa=f"خلاصه فروش و سفارش‌ها — {tf_fa}",
            preferred_chart="kpi",
            metrics_used=["net_revenue", "gross_revenue", "average_order_value"],
            assumptions_en=[f"Scope: {tf_en}."],
            assumptions_fa=[f"بازه زمانی: {tf_fa}."],
            next_context=AnalystContext(last_intent="overall_revenue_summary", last_metric="net_revenue", last_sql=sql),
        )

    # Fallback: ask user for clarification instead of guessing
    return PlannedQuery(
        kind="clarification",
        intent="unmatched_clarification",
        message_en=(
            "I could not map that phrasing unambiguously to our e-commerce & logistics semantic layer. "
            "Try one of these verified analytical questions:"
            if lang == "en"
            else "عبارت شما به یک شاخص مشخص در لایه معنایی نگاشت نشد. لطفاً یکی از پرسش‌های زیر را انتخاب کنید:"
        ),
        message_fa="عبارت شما به یک شاخص مشخص در لایه معنایی نگاشت نشد. لطفاً یکی از پرسش‌های زیر را انتخاب کنید:",
        clarification_options=[
            ClarificationOption(
                label_en="Plot sales by month over the last six months",
                label_fa="روند فروش ماهانه در ۶ ماه گذشته",
                query_en="Plot sales by month over the last six months.",
                query_fa="روند فروش ماهانه در ۶ ماه گذشته را نشان بده.",
            ),
            ClarificationOption(
                label_en="Which delivery zones have the highest delay rate?",
                label_fa="کدام منطقه بیشترین تاخیر ارسال را داشته است؟",
                query_en="Which delivery zones have the highest delay rate?",
                query_fa="کدوم منطقه بیشترین تاخیر در ارسال سفارش رو داشته؟",
            ),
            ClarificationOption(
                label_en="What is the repeat purchase rate?",
                label_fa="نرخ خرید مجدد چقدر است؟",
                query_en="What is the repeat purchase rate?",
                query_fa="نرخ خرید مجدد مشتریان چقدر است؟",
            ),
        ],
    )
