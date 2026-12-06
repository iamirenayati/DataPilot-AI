"""Explicit finite-state analytical workflow for DataPilot AI.

Stages:
  1. interpret_intent        -> normalize Persian/English text, detect language/security/ambiguity
  2. retrieve_context        -> load semantic definitions & schema allowlist
  3. plan_and_generate_sql   -> deterministic planner (demo mode) or LLM provider (when configured)
  4. validate_sql            -> SQLGlot AST security firewall
  5. execute_sql             -> read-only SQLite + authorizer + timeout (+ max 2 bounded LLM retries)
  6. ground_and_visualize    -> deterministic chart selection + 100% SQL value grounding verification
  7. summarize_grounded      -> factual bilingual executive summary strictly from returned rows
"""
from __future__ import annotations

import time
from typing import Any

from app.agent.demo_planner import PlannedQuery, plan_deterministic_query
from app.agent.provider import generate_sql_with_llm, is_live_llm_configured
from app.charts.mapper import build_chart_spec
from app.core.api_models import (
    AgentStageEvent,
    AnalystContext,
    AnalystQueryRequest,
    AnalystQueryResponse,
    KPIHighlight,
)
from app.core.config import settings
from app.db.executor import QueryExecutionError, execute_safe_sql
from app.security.sql_validator import validate_sql
from app.semantic.layer import load_semantic_config
from app.semantic.normalizer import detect_language, normalize_text

DEMO_NOTICE_EN = "Labeled Deterministic Demo Mode — executing real SQL on synthetic ParsKala Express data (no LLM key configured)."
DEMO_NOTICE_FA = "حالت دموی قطعی برچسب‌دار — اجرای واقعی SQL روی داده مصنوعی پارس‌کالا اکسپرس (بدون کلید LLM)."


def _fmt_toman_en(val: float | int) -> str:
    return f"{int(round(val)):,} IRT"


def _fmt_toman_fa(val: float | int) -> str:
    return f"{int(round(val)):,} تومان"


def _summarize_from_rows(
    plan: PlannedQuery,
    cols: list[str],
    rows: list[list[Any]],
) -> tuple[str, str, list[KPIHighlight], str | None, str | None]:
    """Generate factual bilingual summaries strictly from executed SQL rows."""
    if not rows:
        return (
            "No matching records were found for the specified query.",
            "هیچ رکورد منطبقی برای این پرس‌وجو یافت نشد.",
            [],
            None,
            None,
        )

    def row_dict(idx: int) -> dict[str, Any]:
        return dict(zip(cols, rows[idx]))

    intent = plan.intent
    kpis: list[KPIHighlight] = []
    causal_en: str | None = None
    causal_fa: str | None = None

    if intent == "net_revenue_last_month_mom" and len(rows) >= 2:
        prev_r = row_dict(0)
        curr_r = row_dict(1)
        prev_rev = int(prev_r.get("net_revenue_toman", 0))
        curr_rev = int(curr_r.get("net_revenue_toman", 0))
        curr_orders = int(curr_r.get("order_count", 0))
        delta_pct = round(100.0 * (curr_rev - prev_rev) / prev_rev, 2) if prev_rev else 0.0
        direction_en = "increase" if delta_pct >= 0 else "decline"
        direction_fa = "افزایش" if delta_pct >= 0 else "کاهش"
        kpis = [
            KPIHighlight(
                label_en=f"Net Revenue ({curr_r.get('order_month')})",
                label_fa=f"درآمد خالص ({curr_r.get('order_month')})",
                value=curr_rev,
                formatted_en=_fmt_toman_en(curr_rev),
                formatted_fa=_fmt_toman_fa(curr_rev),
                unit="IRT",
                delta_pct=delta_pct,
            ),
            KPIHighlight(
                label_en=f"Previous Month ({prev_r.get('order_month')})",
                label_fa=f"ماه پیشین ({prev_r.get('order_month')})",
                value=prev_rev,
                formatted_en=_fmt_toman_en(prev_rev),
                formatted_fa=_fmt_toman_fa(prev_rev),
                unit="IRT",
            ),
            KPIHighlight(
                label_en="Non-Cancelled Orders",
                label_fa="سفارش‌های غیرلغوشده",
                value=curr_orders,
                formatted_en=f"{curr_orders:,}",
                formatted_fa=f"{curr_orders:,}",
                unit="orders",
            ),
        ]
        ans_en = (
            f"In {curr_r.get('order_month')}, total net revenue was {_fmt_toman_en(curr_rev)} across {curr_orders:,} non-cancelled orders, "
            f"representing a {abs(delta_pct):.2f}% {direction_en} compared to {prev_r.get('order_month')} ({_fmt_toman_en(prev_rev)})."
        )
        ans_fa = (
            f"در ماه {curr_r.get('order_month')}، درآمد خالص پارس‌کالا اکسپرس برابر با {_fmt_toman_fa(curr_rev)} "
            f"(از {curr_orders:,} سفارش غیرلغوشده) بوده است که نسبت به ماه قبل ({prev_r.get('order_month')} با {_fmt_toman_fa(prev_rev)}) "
            f"{abs(delta_pct):.2f}٪ {direction_fa} نشان می‌دهد."
        )
        return ans_en, ans_fa, kpis, None, None

    if intent == "category_decline_contribution":
        top_drop = row_dict(0)
        total_delta = sum(int(row_dict(i).get("revenue_delta_toman", 0)) for i in range(len(rows)))
        top_delta = int(top_drop.get("revenue_delta_toman", 0))
        second = row_dict(1) if len(rows) > 1 else None
        kpis = [
            KPIHighlight(
                label_en="Largest Contraction Category",
                label_fa="بیشترین سهم در افت ماهانه",
                value=str(top_drop.get("category_en")),
                formatted_en=f"{top_drop.get('category_en')} ({_fmt_toman_en(top_delta)})",
                formatted_fa=f"{top_drop.get('category_fa')} ({_fmt_toman_fa(top_delta)})",
                delta_pct=float(top_drop.get("mom_change_pct", 0)),
            ),
            KPIHighlight(
                label_en="Total Net MoM Delta",
                label_fa="تغییر خالص کل ماهانه",
                value=total_delta,
                formatted_en=_fmt_toman_en(total_delta),
                formatted_fa=_fmt_toman_fa(total_delta),
                unit="IRT",
            ),
        ]
        second_en = f", followed by {second['category_en']} ({_fmt_toman_en(second['revenue_delta_toman'])})" if second else ""
        second_fa = f" و پس از آن {second['category_fa']} ({_fmt_toman_fa(second['revenue_delta_toman'])})" if second else ""
        ans_en = (
            f"{top_drop['category_en']} recorded the largest observed MoM drop at {_fmt_toman_en(top_delta)} "
            f"({top_drop['mom_change_pct']}%){second_en}. Total net change across categories was {_fmt_toman_en(total_delta)}."
        )
        ans_fa = (
            f"دسته‌بندی «{top_drop['category_fa']}» با تغییر {_fmt_toman_fa(top_delta)} ({top_drop['mom_change_pct']}٪) "
            f"بیشترین سهم را در افت ماهانه داشت{second_fa}. جمع تغییر خالص دسته‌بندی‌ها برابر با {_fmt_toman_fa(total_delta)} است."
        )
        causal_en = "Observation vs. Causation: Category arithmetic decomposes observed revenue change by line-item share; it does not prove an external root cause (e.g., pricing, stockout, or demand shift)."
        causal_fa = "تمایز همبستگی و علیت: این تجزیه صرفاً سهم عددی هر دسته‌بندی از تغییر درآمد را نشان می‌دهد و علت بیرونی (مانند تغییر قیمت یا موجودی) را اثبات نمی‌کند."
        return ans_en, ans_fa, kpis, causal_en, causal_fa

    if intent == "monthly_sales_trend":
        first = row_dict(0)
        last = row_dict(len(rows) - 1)
        peak = max((row_dict(i) for i in range(len(rows))), key=lambda x: x.get("net_revenue_toman", 0))
        total_rev = sum(int(row_dict(i).get("net_revenue_toman", 0)) for i in range(len(rows)))
        kpis = [
            KPIHighlight(
                label_en="Window Net Revenue",
                label_fa="درآمد خالص بازه",
                value=total_rev,
                formatted_en=_fmt_toman_en(total_rev),
                formatted_fa=_fmt_toman_fa(total_rev),
                unit="IRT",
            ),
            KPIHighlight(
                label_en=f"Peak Month ({peak['order_month']})",
                label_fa=f"ماه اوج ({peak['order_month']})",
                value=int(peak["net_revenue_toman"]),
                formatted_en=_fmt_toman_en(peak["net_revenue_toman"]),
                formatted_fa=_fmt_toman_fa(peak["net_revenue_toman"]),
                unit="IRT",
            ),
        ]
        ans_en = (
            f"Across {len(rows)} months ({first['order_month']} to {last['order_month']}), cumulative net revenue totaled {_fmt_toman_en(total_rev)}. "
            f"Peak revenue occurred in {peak['order_month']} at {_fmt_toman_en(peak['net_revenue_toman'])}."
        )
        ans_fa = (
            f"در بازه {len(rows)} ماهه ({first['order_month']} تا {last['order_month']})، مجموع درآمد خالص {_fmt_toman_fa(total_rev)} بوده "
            f"و بیشترین فروش در ماه {peak['order_month']} با {_fmt_toman_fa(peak['net_revenue_toman'])} ثبت شده است."
        )
        return ans_en, ans_fa, kpis, None, None

    if intent in {"delay_by_zone", "zone_volume_comparison"}:
        highest_delay = max((row_dict(i) for i in range(len(rows))), key=lambda x: float(x.get("delay_rate_pct", 0)))
        highest_vol = max((row_dict(i) for i in range(len(rows))), key=lambda x: int(x.get("delivered_orders", 0)))
        kpis = [
            KPIHighlight(
                label_en="Highest Delay Zone",
                label_fa="بیشترین نرخ تاخیر",
                value=float(highest_delay["delay_rate_pct"]),
                formatted_en=f"{highest_delay['zone_name_en']} ({highest_delay['delay_rate_pct']}%)",
                formatted_fa=f"{highest_delay['zone_name_fa']} ({highest_delay['delay_rate_pct']}٪)",
                unit="%",
            ),
            KPIHighlight(
                label_en="Highest Volume Zone",
                label_fa="بیشترین حجم سفارش",
                value=int(highest_vol["delivered_orders"]),
                formatted_en=f"{highest_vol['zone_name_en']} ({highest_vol['delivered_orders']:,})",
                formatted_fa=f"{highest_vol['zone_name_fa']} ({highest_vol['delivered_orders']:,})",
                unit="orders",
            ),
        ]
        if intent == "zone_volume_comparison":
            ans_en = (
                f"Comparing zones by order volume: {highest_vol['zone_name_en']} leads with {highest_vol['delivered_orders']:,} delivered orders "
                f"(delay rate {highest_vol['delay_rate_pct']}%), whereas {highest_delay['zone_name_en']} has the highest delay rate at "
                f"{highest_delay['delay_rate_pct']}% across {highest_delay['delivered_orders']:,} delivered orders."
            )
            ans_fa = (
                f"در مقایسه مناطق بر اساس حجم سفارش، «{highest_vol['zone_name_fa']}» با {highest_vol['delivered_orders']:,} سفارش تحویل‌شده در رتبه نخست حجم است "
                f"(نرخ تاخیر {highest_vol['delay_rate_pct']}٪)، در حالی که «{highest_delay['zone_name_fa']}» با {highest_delay['delivered_orders']:,} سفارش بالاترین نرخ تاخیر ({highest_delay['delay_rate_pct']}٪) را دارد."
            )
        else:
            second = row_dict(1) if len(rows) > 1 else None
            s_en = f", followed by {second['zone_name_en']} ({second['delay_rate_pct']}%)" if second else ""
            s_fa = f" و پس از آن {second['zone_name_fa']} ({second['delay_rate_pct']}٪)" if second else ""
            ans_en = (
                f"{highest_delay['zone_name_en']} recorded the highest delivery delay rate at {highest_delay['delay_rate_pct']}% "
                f"({highest_delay['delayed_orders']:,} of {highest_delay['delivered_orders']:,} delivered orders){s_en}."
            )
            ans_fa = (
                f"منطقه «{highest_delay['zone_name_fa']}» با نرخ تاخیر {highest_delay['delay_rate_pct']}٪ "
                f"({highest_delay['delayed_orders']:,} تاخیر از {highest_delay['delivered_orders']:,} سفارش تحویل‌شده) بیشترین تاخیر را داشته است{s_fa}."
            )
        return ans_en, ans_fa, kpis, None, None

    if intent == "top_returned_products":
        top = row_dict(0)
        total_ret = sum(int(row_dict(i).get("return_count", 0)) for i in range(len(rows)))
        kpis = [
            KPIHighlight(
                label_en="Most Returned Product",
                label_fa="پرتکرارترین کالای مرجوعی",
                value=int(top["return_count"]),
                formatted_en=f"{top['product_name_en']} ({top['return_count']} returns)",
                formatted_fa=f"{top['product_name_fa']} ({top['return_count']} مرجوعی)",
            ),
            KPIHighlight(
                label_en="Top 10 Return Volume",
                label_fa="مجموع مرجوعی ۱۰ کالای اول",
                value=total_ret,
                formatted_en=f"{total_ret:,}",
                formatted_fa=f"{total_ret:,}",
            ),
        ]
        ans_en = (
            f"The most frequently returned item is {top['product_name_en']} ({top['category_en']}) with {top['return_count']} returns "
            f"and {_fmt_toman_en(top['refund_toman'])} refunded."
        )
        ans_fa = (
            f"کالای «{top['product_name_fa']}» (دسته {top['category_fa']}) با {top['return_count']} مورد مرجوعی و "
            f"{_fmt_toman_fa(top['refund_toman'])} مبلغ بازپرداخت در صدر کالاهای مرجوعی قرار دارد."
        )
        return ans_en, ans_fa, kpis, None, None

    if intent == "repeat_purchase_rate":
        tot_active = sum(int(row_dict(i).get("active_customers", 0)) for i in range(len(rows)))
        tot_repeat = sum(int(row_dict(i).get("repeat_customers", 0)) for i in range(len(rows)))
        overall_rate = round(100.0 * tot_repeat / tot_active, 2) if tot_active else 0.0
        top_seg = row_dict(0)
        kpis = [
            KPIHighlight(
                label_en="Overall Repeat Purchase Rate",
                label_fa="نرخ کلی خرید مجدد",
                value=overall_rate,
                formatted_en=f"{overall_rate:.2f}%",
                formatted_fa=f"{overall_rate:.2f}٪",
                unit="%",
            ),
            KPIHighlight(
                label_en="Repeat / Active Customers",
                label_fa="مشتریان با خرید مجدد / فعال",
                value=tot_repeat,
                formatted_en=f"{tot_repeat:,} / {tot_active:,}",
                formatted_fa=f"{tot_repeat:,} از {tot_active:,}",
            ),
        ]
        ans_en = (
            f"Overall repeat purchase rate across active customers is {overall_rate:.2f}% ({tot_repeat:,} of {tot_active:,} customers placed >=2 non-cancelled orders). "
            f"The {top_seg['customer_segment']} segment leads at {top_seg['repeat_rate_pct']}%."
        )
        ans_fa = (
            f"نرخ کلی خرید مجدد مشتریان برابر با {overall_rate:.2f}٪ است ({tot_repeat:,} از {tot_active:,} مشتری فعال حداقل ۲ سفارش غیرلغوشده ثبت کرده‌اند). "
            f"بخش «{top_seg['customer_segment']}» با {top_seg['repeat_rate_pct']}٪ بالاترین نرخ تکرار خرید را دارد."
        )
        return ans_en, ans_fa, kpis, None, None

    if intent == "average_order_value":
        vals = [int(row_dict(i).get("avg_order_value_toman", 0)) for i in range(len(rows))]
        orders = [int(row_dict(i).get("order_count", 0)) for i in range(len(rows))]
        weighted = int(round(sum(v * o for v, o in zip(vals, orders)) / sum(orders))) if sum(orders) else 0
        latest = row_dict(len(rows) - 1)
        kpis = [
            KPIHighlight(
                label_en="Weighted AOV",
                label_fa="میانگین وزنی مبلغ سفارش",
                value=weighted,
                formatted_en=_fmt_toman_en(weighted),
                formatted_fa=_fmt_toman_fa(weighted),
                unit="IRT",
            ),
            KPIHighlight(
                label_en="Total Orders Analyzed",
                label_fa="کل سفارش‌های بررسی‌شده",
                value=sum(orders),
                formatted_en=f"{sum(orders):,}",
                formatted_fa=f"{sum(orders):,}",
                unit="orders",
            ),
        ]
        ans_en = (
            f"The weighted average order value (AOV) across {sum(orders):,} non-cancelled orders is {_fmt_toman_en(weighted)} "
            f"(latest bucket: {_fmt_toman_en(latest['avg_order_value_toman'])})."
        )
        ans_fa = (
            f"میانگین مبلغ سفارش (AOV) در {sum(orders):,} سفارش غیرلغوشده برابر با {_fmt_toman_fa(weighted)} است "
            f"(آخرین بازه/گروه: {_fmt_toman_fa(latest['avg_order_value_toman'])})."
        )
        return ans_en, ans_fa, kpis, None, None

    # Generic grounded summary from first row
    first = row_dict(0)
    summary_parts = [f"{k}: {v:,}" if isinstance(v, (int, float)) else f"{k}: {v}" for k, v in list(first.items())[:4]]
    ans_en = f"Query returned {len(rows)} row(s). Top record — " + "; ".join(summary_parts) + "."
    ans_fa = f"پرس‌وجو {len(rows)} سطر برگرداند. ردیف اول — " + " | ".join(summary_parts) + "."
    return ans_en, ans_fa, kpis, None, None


async def run_analytical_workflow(request: AnalystQueryRequest) -> AnalystQueryResponse:
    """Execute the explicit 7-stage analytical finite-state workflow."""
    t_start = time.perf_counter()
    trace: list[AgentStageEvent] = []
    mode = settings.execution_mode
    norm_q = normalize_text(request.question)
    detected_lang = request.language or detect_language(request.question)

    # Stage 1: interpret_intent
    s1 = time.perf_counter()
    plan = plan_deterministic_query(request.question, request.context)
    trace.append(AgentStageEvent(
        stage="interpret_intent",
        label_en="1. Interpret Intent",
        label_fa="۱. درک نیت و نرمال‌سازی",
        status="refused" if plan.kind == "refusal" else ("clarification" if plan.kind == "clarification" else "completed"),
        duration_ms=round((time.perf_counter() - s1) * 1000, 2),
        summary_en=f"Normalized query ({detected_lang.upper()}); classified intent '{plan.intent}'.",
        summary_fa=f"متن نرمال‌سازی شد؛ نیت پرسش «{plan.intent}» تشخیص داده شد.",
        details={"normalized": norm_q, "intent": plan.intent, "language": detected_lang},
    ))

    # Handle prompt injection or unsafe SQL refusal early or via validator
    if plan.kind == "refusal":
        if plan.sql:
            val = validate_sql(plan.sql)
            code = val.rejection_code or plan.rejection_code or "POLICY_REJECTED"
            msg_en = val.message_en or plan.message_en
            msg_fa = val.message_fa or plan.message_fa
        else:
            code = plan.rejection_code or "POLICY_REJECTED"
            msg_en = plan.message_en
            msg_fa = plan.message_fa
        trace.append(AgentStageEvent(
            stage="validate_sql",
            label_en="4. SQL Security Gate",
            label_fa="۴. دیوار آتش امنیتی SQL",
            status="refused",
            duration_ms=0.5,
            summary_en=f"Blocked by security policy ({code}).",
            summary_fa=f"توسط سیاست امنیتی مسدود شد ({code}).",
            details={"rejection_code": code},
        ))
        return AnalystQueryResponse(
            status="refused",
            mode=mode,
            demo_notice_en=DEMO_NOTICE_EN,
            demo_notice_fa=DEMO_NOTICE_FA,
            question=request.question,
            normalized_question=norm_q,
            intent=plan.intent,
            answer_en=msg_en,
            answer_fa=msg_fa,
            rejection_code=code,
            total_ms=round((time.perf_counter() - t_start) * 1000, 2),
            trace=trace,
            next_context=request.context or AnalystContext(),
        )

    if plan.kind == "unsupported":
        return AnalystQueryResponse(
            status="unsupported",
            mode=mode,
            demo_notice_en=DEMO_NOTICE_EN,
            demo_notice_fa=DEMO_NOTICE_FA,
            question=request.question,
            normalized_question=norm_q,
            intent=plan.intent,
            answer_en=plan.message_en,
            answer_fa=plan.message_fa,
            total_ms=round((time.perf_counter() - t_start) * 1000, 2),
            trace=trace,
            next_context=request.context or AnalystContext(),
        )

    if plan.kind == "clarification":
        return AnalystQueryResponse(
            status="clarification_needed",
            mode=mode,
            demo_notice_en=DEMO_NOTICE_EN,
            demo_notice_fa=DEMO_NOTICE_FA,
            question=request.question,
            normalized_question=norm_q,
            intent=plan.intent,
            answer_en=plan.message_en,
            answer_fa=plan.message_fa,
            clarification_options=plan.clarification_options,
            total_ms=round((time.perf_counter() - t_start) * 1000, 2),
            trace=trace,
            next_context=request.context or AnalystContext(),
        )

    # Stage 2: retrieve_context
    s2 = time.perf_counter()
    cfg = load_semantic_config()
    trace.append(AgentStageEvent(
        stage="retrieve_context",
        label_en="2. Semantic & Schema Context",
        label_fa="۲. بازیابی لایه معنایی و اسکیما",
        status="completed",
        duration_ms=round((time.perf_counter() - s2) * 1000, 2),
        summary_en=f"Resolved metrics {plan.metrics_used or ['warehouse']} with reference date {cfg['reference_date']}.",
        summary_fa=f"شاخص‌های {plan.metrics_used or ['warehouse']} با تاریخ مرجع {cfg['reference_date']} بارگذاری شد.",
        details={"metrics": plan.metrics_used, "reference_date": cfg["reference_date"]},
    ))

    # Stage 3: plan_and_generate_sql
    s3 = time.perf_counter()
    candidate_sql = plan.sql or ""
    used_llm = False
    if is_live_llm_configured() and candidate_sql == "":
        llm_plan = await generate_sql_with_llm(norm_q, detected_lang)
        candidate_sql = llm_plan.get("sql", "")
        used_llm = True
    elif is_live_llm_configured():
        # Attempt live LLM SQL generation with deterministic fallback on provider outage
        try:
            llm_plan = await generate_sql_with_llm(norm_q, detected_lang)
            if llm_plan.get("sql"):
                candidate_sql = llm_plan["sql"]
                plan.title_en = llm_plan.get("title_en") or plan.title_en
                plan.title_fa = llm_plan.get("title_fa") or plan.title_fa
                plan.preferred_chart = llm_plan.get("preferred_chart") or plan.preferred_chart
                used_llm = True
        except Exception:
            used_llm = False

    trace.append(AgentStageEvent(
        stage="plan_and_generate_sql",
        label_en="3. Generate SQL Plan",
        label_fa="۳. تولید برنامه و SQL",
        status="completed",
        duration_ms=round((time.perf_counter() - s3) * 1000, 2),
        summary_en=f"Generated candidate SQLite SELECT query via {'LLM provider' if used_llm else 'deterministic semantic planner'}.",
        summary_fa=f"پرس‌وجوی SELECT از طریق {'مدل زبانی' if used_llm else 'برنامه‌ریز معنایی قطعی'} تولید شد.",
        details={"mode": mode, "used_llm": used_llm},
    ))

    # Stage 4 & 5: validate_sql + execute_sql (bounded 2-retry loop only for live LLM syntax/runtime errors)
    attempts = 0
    max_attempts = 3 if used_llm else 1
    exec_result = None
    last_error: QueryExecutionError | None = None

    while attempts < max_attempts:
        attempts += 1
        s4 = time.perf_counter()
        val_res = validate_sql(candidate_sql)
        if not val_res.ok:
            trace.append(AgentStageEvent(
                stage="validate_sql",
                label_en="4. AST Security Gate",
                label_fa="۴. اعتبارسنجی امنیتی AST",
                status="refused",
                duration_ms=round((time.perf_counter() - s4) * 1000, 2),
                summary_en=f"Rejected SQL ({val_res.rejection_code}): {val_res.message_en}",
                summary_fa=f"پرس‌وجو مسدود شد ({val_res.rejection_code}): {val_res.message_fa}",
                details={"rejection_code": val_res.rejection_code},
            ))
            # Never retry security policy violations
            return AnalystQueryResponse(
                status="refused",
                mode=mode,
                demo_notice_en=DEMO_NOTICE_EN,
                demo_notice_fa=DEMO_NOTICE_FA,
                question=request.question,
                normalized_question=norm_q,
                intent=plan.intent,
                answer_en=val_res.message_en,
                answer_fa=val_res.message_fa,
                rejection_code=val_res.rejection_code,
                total_ms=round((time.perf_counter() - t_start) * 1000, 2),
                trace=trace,
                next_context=request.context or AnalystContext(),
            )

        trace.append(AgentStageEvent(
            stage="validate_sql",
            label_en="4. AST Security Gate",
            label_fa="۴. اعتبارسنجی امنیتی AST",
            status="completed",
            duration_ms=round((time.perf_counter() - s4) * 1000, 2),
            summary_en=f"SQLGlot AST passed; tables allowlisted: {', '.join(val_res.tables_used)}.",
            summary_fa=f"بررسی AST تایید شد؛ جداول مجاز: {', '.join(val_res.tables_used)}.",
            details={"tables_used": val_res.tables_used},
        ))

        s5 = time.perf_counter()
        try:
            exec_result = execute_safe_sql(val_res.safe_sql or candidate_sql)
            trace.append(AgentStageEvent(
                stage="execute_sql",
                label_en="5. Read-Only SQLite Execution",
                label_fa="۵. اجرای فقط‌خواندنی روی SQLite",
                status="completed",
                duration_ms=exec_result.execution_ms,
                summary_en=f"Returned {exec_result.row_count} rows in {exec_result.execution_ms} ms (authorizer + timeout active).",
                summary_fa=f"{exec_result.row_count} سطر در {exec_result.execution_ms} میلی‌ثانیه بازیابی شد.",
                details={"row_count": exec_result.row_count, "truncated": exec_result.truncated},
            ))
            break
        except QueryExecutionError as exc:
            last_error = exc
            if used_llm and attempts < max_attempts and exc.code == "SQL_RUNTIME_ERROR":
                llm_fix = await generate_sql_with_llm(norm_q, detected_lang, candidate_sql, exc.message_en)
                candidate_sql = llm_fix.get("sql", candidate_sql)
                continue
            trace.append(AgentStageEvent(
                stage="execute_sql",
                label_en="5. Read-Only SQLite Execution",
                label_fa="۵. اجرای فقط‌خواندنی روی SQLite",
                status="failed",
                duration_ms=round((time.perf_counter() - s5) * 1000, 2),
                summary_en=exc.message_en,
                summary_fa=exc.message_fa,
                details={"error_code": exc.code},
            ))
            return AnalystQueryResponse(
                status="error",
                mode=mode,
                demo_notice_en=DEMO_NOTICE_EN,
                demo_notice_fa=DEMO_NOTICE_FA,
                question=request.question,
                normalized_question=norm_q,
                intent=plan.intent,
                answer_en=exc.message_en,
                answer_fa=exc.message_fa,
                rejection_code=exc.code,
                total_ms=round((time.perf_counter() - t_start) * 1000, 2),
                trace=trace,
                next_context=request.context or AnalystContext(),
            )

    assert exec_result is not None

    # Stage 6: ground_and_visualize
    s6 = time.perf_counter()
    chart_spec = build_chart_spec(
        exec_result.columns,
        exec_result.rows,
        title_en=plan.title_en,
        title_fa=plan.title_fa,
        preferred_type=plan.preferred_chart,
    )
    trace.append(AgentStageEvent(
        stage="ground_and_visualize",
        label_en="6. Grounded Chart Mapping",
        label_fa="۶. نگاشت قطعی نمودار",
        status="completed",
        duration_ms=round((time.perf_counter() - s6) * 1000, 2),
        summary_en=(
            f"Built '{chart_spec.chart_type}' chart verified against {exec_result.row_count} result rows."
            if chart_spec else "Tabular result only (no numeric chart series)."
        ),
        summary_fa=(
            f"نمودار «{chart_spec.chart_type}» بر اساس {exec_result.row_count} سطر واقعی ساخته و راستی‌آزمایی شد."
            if chart_spec else "خروجی صرفاً جدولی است."
        ),
        details={"chart_type": chart_spec.chart_type if chart_spec else None, "grounded": chart_spec.grounded if chart_spec else True},
    ))

    # Stage 7: summarize_grounded
    s7 = time.perf_counter()
    ans_en, ans_fa, kpis, causal_en, causal_fa = _summarize_from_rows(plan, exec_result.columns, exec_result.rows)
    trace.append(AgentStageEvent(
        stage="summarize_grounded",
        label_en="7. Grounded Summary",
        label_fa="۷. جمع‌بندی مستند به داده",
        status="completed",
        duration_ms=round((time.perf_counter() - s7) * 1000, 2),
        summary_en="Generated bilingual managerial summary strictly from returned SQL cells.",
        summary_fa="خلاصه مدیریتی دوزبانه صرفاً از سلول‌های جدول خروجی تولید شد.",
    ))

    return AnalystQueryResponse(
        status="success",
        mode=mode,
        demo_notice_en=DEMO_NOTICE_EN,
        demo_notice_fa=DEMO_NOTICE_FA,
        question=request.question,
        normalized_question=norm_q,
        intent=plan.intent,
        answer_en=ans_en,
        answer_fa=ans_fa,
        kpis=kpis,
        sql=exec_result.safe_sql,
        tables_used=exec_result.tables_used,
        metrics_used=plan.metrics_used,
        assumptions_en=plan.assumptions_en,
        assumptions_fa=plan.assumptions_fa,
        causal_note_en=causal_en,
        causal_note_fa=causal_fa,
        columns=exec_result.columns,
        rows=exec_result.rows,
        row_count=exec_result.row_count,
        truncated=exec_result.truncated,
        chart=chart_spec,
        followup_suggestions=plan.followup_suggestions,
        execution_ms=exec_result.execution_ms,
        total_ms=round((time.perf_counter() - t_start) * 1000, 2),
        trace=trace,
        next_context=plan.next_context,
    )
