# Upstream Attribution & Key Engineering Decisions

## Upstream Attribution
- **Upstream Base:** [`predictivelabsai/FastBI`](https://github.com/predictivelabsai/FastBI) (`MIT License`, Copyright (c) 2026 Predictive Labs Ltd)
- **Pinned Commit SHA:** `e663188c90026118a769788c4e7ca5098c915721`
- **Reused MIT Idioms:** `ErrorDetail` / `ErrorEnvelope` / `HealthResponse` / `PaginationMeta` from `web/api_core.py`, and numeric coercion + tabular chart-shape idioms from `web/charts.py`.
- **Original Additions:** Synthetic Iranian e-commerce/logistics database, bilingual YAML semantic layer, Persian/Arabic normalizer, SQLGlot AST firewall + SQLite `mode=ro` + `set_authorizer` + `set_progress_handler`, 7-stage analytical workflow, React/TypeScript Persian RTL UI, 28-case eval harness, and 30 pytest tests.

---

## Five Key Engineering Decisions

1. **Multi-Layer SQL Security over Regex or Prompts:** FastBI's upstream `db.py` relied on regex checks over a writable connection. DataPilot AI parses the full SQLite AST with SQLGlot and enforces `mode=ro`, `PRAGMA query_only`, C-level `set_authorizer`, and a `2.5s` progress handler.
2. **YAML Semantic Layer + CTE Pre-Aggregation:** `orders` to `returns` is `1:N`. Pre-aggregating `returns` by `order_id` inside a CTE avoids silently duplicating `orders.net_amount_toman` (explicitly verified by `test_net_revenue_prevents_join_fanout`).
3. **Persian Normalization + Schema Context:** Standardizing Arabic/Persian `ي`/`ك`, ZWNJ, Persian numerals, and colloquial tokens (`کدوم`, `تاخیر`) prevents hallucinated columns and enables accurate bilingual intent resolution.
4. **Deterministic Chart Grounding:** Chart types are chosen from SQL result shapes (`date` -> `line`, `1 row` -> `kpi`, `2 metrics` -> `grouped_bar`), and `verify_chart_grounding()` asserts every plotted value matches executed SQL cells verbatim.
5. **Selective Open-Source Reuse:** Keeping FastBI's MIT API/chart idioms while replacing Neo4j/FastHTML/Frappe with FastAPI + SQLGlot + React/TypeScript kept scope lean and production-focused.
