# LLM Provider Configuration

By default, DataPilot AI runs in **Labeled Deterministic Demo Mode** — it requires zero API keys and still executes **real SQLite queries** through the full SQLGlot AST firewall and grounded chart mapper.

---

## 1. Enabling an OpenAI-Compatible Provider

Create `.env` in the repository root (already listed in `.gitignore`):

```env
LLM_PROVIDER=openai_compatible
LLM_BASE_URL=https://api.openai.com/v1
LLM_API_KEY=sk-...
LLM_MODEL=gpt-4o-mini
```

### Example: Groq
```env
LLM_PROVIDER=openai_compatible
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_API_KEY=gsk_...
LLM_MODEL=llama-3.1-8b-instant
```
> **Note on Network Access:** Some cloud providers (e.g., Groq) return `403 Access denied` on restricted IP/regional networks. If the configured endpoint fails, DataPilot AI never crashes: domain queries fall back transparently to the deterministic SQL planner (logged in Stage 3 `fallback_error`) and free-form queries return a clean `LLM_PROVIDER_ERROR`.

---

## 2. Enabling Local Ollama

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:7b-instruct
```

---

## 3. Safety Guarantees in Live LLM Mode
1. **API keys remain strictly server-side** (`backend/app/agent/provider.py`); `/api/health` exposes only `execution_mode` and `llm_model`, never `LLM_API_KEY`.
2. **Every LLM-generated SQL query** is parsed by `SQLGlot`, checked against the 8-table/column/function allowlist, clamped to `LIMIT 500`, and executed on `file:...?mode=ro` with `set_authorizer` and a 2.5s timeout.
3. **Bounded Self-Correction:** Syntax or column typos trigger at most 2 LLM repair retries; security policy violations (`DROP`, `DELETE`, `PRAGMA`, `ATTACH`, `sqlite_master`) are **never retried** and are rejected immediately.
