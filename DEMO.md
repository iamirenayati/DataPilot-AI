# Demo Script, Portfolio Metadata & Interview Engineering Decisions (`DEMO.md`)

---

## 1. Portfolio Metadata

- **Title:** DataPilot AI — Persian-First Agentic BI Analyst
- **One-Line Description:** Bilingual (Persian RTL / English LTR) agentic business intelligence analyst that translates natural-language questions into AST-validated read-only SQL, live SQLite results, grounded charts, and executive insights.
- **Stack:** Python 3.12+, FastAPI, SQLGlot, SQLite (`mode=ro` + `set_authorizer`), PyYAML, React 19, TypeScript, Tailwind CSS v4, Recharts, Pytest.
- **Core Features:** 8-table synthetic Iranian e-commerce/logistics dataset (7,200 orders, Toman `IRT`), YAML semantic layer with 6 KPIs, 7-stage inspectable agent workflow, multi-layer SQL security firewall, 28-case evaluation harness, bilingual RTL/LTR UI.
- **Demo URL:** `http://127.0.0.1:8000` *(local startup; deployable via `Dockerfile` / `docker-compose.yml`)*
- **Upstream Attribution:** Built on [`predictivelabsai/FastBI`](https://github.com/predictivelabsai/FastBI) (`MIT`, commit `e663188c90026118a769788c4e7ca5098c915721`).

---

## 2. 60–90 Second Recruiter Demo Script

1. **0:00–0:15 (Overview & Bilingual RTL/LTR):** Open `http://127.0.0.1:8000`. Highlight the Persian-first RTL executive dashboard for **ParsKala Express (پارس‌کالا اکسپرس)**, synthetic dataset badge (7,200 orders, ref `2026-03-31`, Toman `IRT`), and click **"ماه گذشته (۲۰۲۶-۰۳)"** to show all 6 KPIs and charts re-computing live from SQL.
2. **0:15–0:35 (Persian AI Analyst + Follow-Up):** Switch to **تحلیلگر هوشمند AI**, click **"کدوم منطقه بیشترین تاخیر در ارسال سفارش رو داشته؟"**. Show Ahvaz & South (`33.13%`), the **100% SQL-Grounded** Recharts chart, expandable SQL (`SELECT ... FROM shipments JOIN delivery_zones`), and the 7-stage **Agent Trace Inspector**. Click the follow-up chip **"مقایسه این مناطق بر اساس تعداد سفارش"** to show conversational carryover (`Tehran Central: 2,328` vs `Ahvaz: 489`).
3. **0:35–0:55 (English Toggle + Root-Cause Discipline):** Toggle **EN** in the header (`dir="ltr"`), click **"Which categories contributed most to the monthly decline?"**. Point out the category delta breakdown (`Electronics & Digital` & `Home Appliances`) and the explicit **Observation vs. Causation** disclaimer.
4. **0:55–1:15 (SQL Security & Verified Evaluation):** Click the **"Security Test (`DROP TABLE orders;`)"** chip to show the `NON_SELECT_BLOCKED` refusal shield, then open **Evaluation & Security** to show the live 28/28 deterministic eval report (`not_run` honestly shown for live LLM) and 13/13 AST security battery.

---

## 3. Five Key Engineering Decisions (Interview Prep for Amir)

1. **Why Multi-Layer Query Safety (SQLGlot AST + SQLite `mode=ro` + `set_authorizer` + `set_progress_handler`) instead of Regex or Prompts?**  
   FastBI's upstream `db.py` used a regex keyword filter on a writable SQLite connection, which can be bypassed by comments, CTEs, system tables (`sqlite_master`), or resource-exhausting recursive CTEs (`WITH RECURSIVE`). DataPilot AI treats all generated SQL as untrusted code: **SQLGlot** parses the full SQLite AST across CTEs/subqueries/unions and allowlists only the 8 business tables/columns/safe functions, while SQLite enforces `mode=ro`, `PRAGMA query_only`, a C-level `set_authorizer`, a 2.5s `set_progress_handler` deadline, and a concurrency semaphore.

2. **Why a YAML Semantic Layer + CTE Pre-Aggregation for `Net Revenue`?**  
   In e-commerce schemas, `orders` to `returns` is `1:N` (an order can have multiple returned items). A naive `LEFT JOIN returns` duplicates `orders.net_amount_toman` per returned item and silently inflates revenue — which our unit test `test_net_revenue_prevents_join_fanout` explicitly catches! Encoding formal formulas in `backend/app/semantic/metrics.yaml` guarantees consistent KPI math (pre-aggregating `returns` by `order_id` in a CTE) and keeps Toman (`IRT`) separate from Rial.

3. **How Retrieval / Schema Context & Persian Normalization Prevent Hallucinated Columns:**  
   Persian users mix Arabic/Persian `ي`/`ك` characters, ZWNJ, Persian numerals (`۰-۹`), and colloquial phrasing (`کدوم منطقه بیشترین تاخیر رو داشته؟`). Instead of letting an LLM guess column names, `normalizer.py` standardizes script variants before intent matching, `layer.py` injects exact column enums and metric formulas into context, and out-of-schema questions (e.g., employee salaries) are cleanly rejected rather than hallucinated.

4. **Why Deterministic Chart Grounding (`ChartMapper` + `verify_chart_grounding`)?**  
   Asking an LLM to output chart JSON directly invites fabricated numbers or mismatched labels. DataPilot AI selects the chart type deterministically from the SQL result shape (`date` -> `line`, `1 row` -> `kpi`, `2 metrics` -> `grouped_bar`, `>6 categories` -> `row`), populates `ChartSpec.data` exclusively from executed SQL cells, and asserts `verify_chart_grounding()` before returning the payload.

5. **Why Reuse FastBI (`MIT`) selectively and Replace Neo4j / FastHTML with FastAPI + React?**  
   Cloning `predictivelabsai/FastBI` (`e663188c`) gave us a clean MIT baseline with API envelope idioms (`web/api_core.py`) and tabular chart payload patterns (`web/charts.py`). However, FastBI's Neo4j/GraphRAG/Frappe/FastHTML stack added unnecessary operational weight and lacked Persian RTL support and AST-level SQL security. Keeping the licensed MIT core while building a focused FastAPI + SQLGlot + React/TypeScript product delivered a much safer, faster, recruiter-ready MVP within 24–48 hours.
