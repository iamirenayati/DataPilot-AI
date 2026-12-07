# How-to-Use Guide

DataPilot AI opens in **Guest Mode** with Persian (`fa`, RTL) as the default interface and an instant **`EN` / `فا`** toggle in the top bar.

---

## 1. Overview Dashboard
- **Timeframe Presets:** `All 12 Months`, `Last 6 Months`, `Q4 (Jan–Mar 2026)`, and `Last Month (Mar 2026)`.
- **Dimension Filters:** Filter KPIs, monthly net revenue area chart, category breakdown, zone delay rates, and top returned products by **Category** and **Delivery Zone**.
- **AI Launch Buttons:** Click **"Analyze last-month dip"** or **"Inspect Zones"** to jump straight to the AI Analyst with pre-populated analytical prompts.

---

## 2. AI Analyst (`تحلیلگر هوشمند AI`)
1. Type any question in Persian or English, or click one of the **9 reproducible showcase chips** (8 analytical queries + 1 `DROP TABLE orders;` security test).
2. Read the **Executive Summary**, **KPI Highlight Pills**, and **Observation vs. Causation** disclaimer (shown automatically on root-cause breakdowns).
3. Inspect the **100% SQL-Grounded Chart** (toggleable between Bar / Line / Donut) and **Result Table** (with UTF-8 BOM CSV export).
4. Expand **SQL & Assumptions** to audit the generated query, source tables, and metric assumptions, or inspect the **7-Stage Agent Trace** (`interpret_intent` → `retrieve_context` → `plan_and_generate_sql` → `validate_sql` → `execute_sql` → `ground_and_visualize` → `summarize_grounded`).
5. Click suggested follow-up chips (e.g. `Compare those zones by order volume` after `Which delivery zones have the highest delay rate?`) to test multi-turn context carryover.

---

## 3. Data Explorer & Semantic Layer
- Inspect all 8 allowlisted business tables, primary/foreign keys, permitted enum values, row counts, and 5-row live synthetic previews.
- Review the 6 machine-readable KPI formulas loaded from `backend/app/semantic/metrics.yaml`.

---

## 4. Evaluation & Security Tab
- Inspect verified results for the **28 reproducible end-to-end cases** and **13 standalone AST security checks**, alongside explicit mode separation (`Live LLM Eval: Not Run` when offline).
