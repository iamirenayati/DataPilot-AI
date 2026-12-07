# How to Use DataPilot AI (`HOW_TO_USE.md`)

DataPilot AI is a bilingual (**Persian RTL / English LTR**) agentic business intelligence assistant for **ParsKala Express (پارس‌کالا اکسپرس)**. It works out of the box in **Guest Mode** with zero sign-up and **zero required API keys** via Labeled Deterministic Demo Mode, and also supports live OpenAI-compatible models (OpenAI, Groq, OpenRouter, Gemini) or local Ollama.

---

## 1. Quick Start Options

### Option A — Windows PowerShell (One Command)
```powershell
.\start.ps1
```
Then open **`http://127.0.0.1:8000`**.

### Option B — Linux / macOS
```bash
chmod +x start.sh && ./start.sh
```
Then open **`http://127.0.0.1:8000`**.

### Option C — Docker Compose
```bash
docker compose up --build
```
Then open **`http://127.0.0.1:8000`**.

### Option D — Developer Mode (Hot Reload)
Run backend and frontend dev servers in two terminals:

```bash
# Terminal 1: FastAPI Backend (port 8000)
python -m venv backend/.venv
backend/.venv/Scripts/python -m pip install -r backend/requirements.txt   # Linux/macOS: backend/.venv/bin/pip
backend/.venv/Scripts/python backend/scripts/seed_db.py
backend/.venv/Scripts/python -m uvicorn app.main:app --app-dir backend --reload --port 8000

# Terminal 2: Vite React Dev Server (port 5173, proxies /api -> 8000)
cd frontend && npm install && npm run dev
```

---

## 2. Walkthrough of the 4 Product Views

### 1. Overview Dashboard (`نمای کلی` / `Overview`)
- **Timeframe Presets:** Switch between **All 12 Months (`2025-04` to `2026-03`)**, **Last 6 Months**, **Q4 (Jan–Mar 2026)**, and **Last Month (`2026-03`)**. Every filter triggers live read-only SQL queries against SQLite.
- **Category & Zone Filters:** Narrow KPIs, revenue trends, and top returned items by any of the 6 categories or 8 Iranian delivery zones.
- **One-Click AI Drill-Down:** Click **"تحلیل افت ماه آخر با هوش مصنوعی"** (`Analyze last-month dip`) or **"بررسی عمیق‌تر"** (`Inspect Zones`) to jump directly into the AI Analyst with that operational question.
- **Language Toggle (`EN` / `فا`):** Switches `<html dir="rtl" lang="fa">` ↔ `<html dir="ltr" lang="en">`, localized numerals, and Toman labels (`تومان` ↔ `IRT`).

### 2. AI Analyst (`تحلیلگر هوشمند AI` / `AI Analyst`)
1. **Ask a Question or Click a Showcase Chip:**
   - Persian examples:
     - `فروش ماه گذشته چقدر بوده؟`
     - `کدوم منطقه بیشترین تاخیر در ارسال سفارش رو داشته؟`
     - `میانگین مبلغ سفارش‌ها چقدر بوده؟`
   - English examples:
     - `Total net revenue last month and change from previous month?`
     - `Which categories contributed most to the monthly decline?`
     - `What is the repeat purchase rate?`
2. **Contextual Follow-Ups:** After inspecting zone delay rates, click **`Compare those zones by order volume`** (`مقایسه این مناطق بر اساس تعداد سفارش`) to carry over the active zone context into a grouped comparison chart.
3. **Inspect Grounded Outputs:**
   - **Executive Summary & KPI Cards** computed strictly from returned SQL rows (plus explicit **Observation vs. Causation** notices on root-cause breakdowns).
   - **100% SQL-Grounded Chart** with chart-type switcher (`Bar` / `Line` / `Donut`).
   - **Result Table & CSV Export:** Click `CSV` to download UTF-8 BOM-encoded results compatible with Excel.
   - **SQL & Assumptions Drawer:** View the exact AST-validated SQLite query, source tables, semantic KPIs used, and calculation assumptions.
   - **Structured Agent Trace Inspector:** Inspect all 7 finite-state stages (`interpret_intent` → `retrieve_context` → `plan_and_generate_sql` → `validate_sql` → `execute_sql` → `ground_and_visualize` → `summarize_grounded`) with millisecond timings.
4. **Test the Security Firewall Live:** Click the red **`Security Test` (`DROP TABLE orders;`)** chip or type `SELECT name FROM sqlite_master` to observe the AST Policy Refusal Shield (`NON_SELECT_BLOCKED`, `FORBIDDEN_CONSTRUCT`) in action.

### 3. Data Explorer (`کاوشگر داده و اسکیما` / `Data Explorer`)
- Browse all **8 allowlisted warehouse tables** (`delivery_zones`, `customers`, `products`, `orders`, `order_items`, `payments`, `shipments`, `returns`), primary/foreign keys, enum values, row counts, and live 5-row synthetic data previews.
- Review the **6 YAML Semantic KPI Definitions** (`gross_revenue`, `net_revenue`, `average_order_value`, `return_rate`, `delay_rate`, `repeat_purchase_rate`) with exact SQL expressions and Persian/English synonyms.

### 4. Evaluation & Security (`ارزیابی و امنیت` / `Evaluation & Security`)
- Inspect the live metrics loaded from `backend/evals/latest_report.json`:
  - **28 Reproducible Analytical & Adversarial Cases** (filterable by Analytical SQL, Security, Ambiguity/Schema)
  - **13 Standalone SQLGlot AST Security Battery Cases**
  - Clear separation between Deterministic Demo results and Live LLM status (`not_run` unless evaluated live).

---

## 3. Configuring a Live LLM Provider (Optional)

Copy `.env.example` to `.env` (gitignored) and configure **one** of the following:

### OpenAI-Compatible Endpoint (OpenAI, Groq, OpenRouter, Together, etc.)
```env
LLM_PROVIDER=openai_compatible
LLM_BASE_URL=https://api.openai.com/v1
LLM_API_KEY=your_api_key_here
LLM_MODEL=gpt-4o-mini
```
*For Groq:* set `LLM_BASE_URL=https://api.groq.com/openai/v1` and `LLM_MODEL=llama-3.1-8b-instant`.  
*(Note: Some providers such as Groq enforce regional/IP network restrictions and return HTTP `403` from restricted networks. DataPilot AI automatically falls back cleanly without crashing.)*

### Local Ollama
```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:7b-instruct
```

When `.env` is configured, the header badge updates to **`Live LLM · <model>`**. Even in live LLM mode, **every generated SQL statement must still pass the SQLGlot AST allowlist and SQLite `mode=ro` + `set_authorizer` sandbox**.

---

## 4. Running Tests & Evaluation Locally

```powershell
# 1. Re-seed deterministic database (7,200 orders, seed 20260401)
backend\.venv\Scripts\python.exe backend\scripts\seed_db.py

# 2. Run 30 unit & integration tests
backend\.venv\Scripts\python.exe -m pytest backend\tests -v

# 3. Run 28-case evaluation harness + 13 AST security checks
backend\.venv\Scripts\python.exe backend\evals\run_eval.py
```
