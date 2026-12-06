# Security Model — DataPilot AI

**Core Principle:** Model-generated SQL (whether from an LLM or a query planner) is **untrusted code** and is never executed directly. Query safety is enforced deterministically in Python and SQLite engine layers — never by LLM prompt instructions alone.

---

## 1. Defense-in-Depth Safeguards

| Layer | File | Enforcement |
|---|---|---|
| **1. Input & Statement Guards** | `backend/app/security/sql_validator.py` | Max 4,000 SQL chars, rejects empty input, strips at most one trailing `;` and blocks multi-statement payloads (`;`), blocks `PRAGMA`, `ATTACH`, `DETACH`, `VACUUM`, `REINDEX`, `sqlite_master`, `sqlite_schema`, `load_extension`, `randomblob`, `readfile`, `writefile`. |
| **2. SQLGlot AST Firewall** | `backend/app/security/sql_validator.py` | Parses in `sqlite` dialect; requires root `exp.Select` or `exp.Union`; blocks `WITH RECURSIVE`; walks full AST (CTEs, subqueries, unions) to reject DDL/DML/admin nodes (`Insert`, `Update`, `Delete`, `Drop`, `Alter`, `Create`, `Command`, `Merge`, etc.); rejects cross-DB table qualifiers (`main.orders`); enforces allowlist over the 8 business tables, columns, and safe SQL functions; clamps `LIMIT` to `<= 500`. |
| **3. Read-Only URI & PRAGMAs** | `backend/app/db/executor.py` | Opens SQLite with `file:...?mode=ro` (`uri=True`) and immediately executes `PRAGMA query_only = ON` and `PRAGMA temp_store = MEMORY`. |
| **4. SQLite Engine Authorizer** | `backend/app/db/executor.py` | Registers `conn.set_authorizer(...)` allowing only `SQLITE_SELECT`, `SQLITE_READ` restricted strictly to the 8 allowlisted tables (denying `sqlite_master` even at C-level), and `SQLITE_FUNCTION` restricted to the safe function allowlist. |
| **5. Execution Bounds & Concurrency** | `backend/app/db/executor.py` | Registers `conn.set_progress_handler(...)` checking a 2.5s monotonic deadline every 10,000 VM opcodes; enforces `threading.Semaphore(4)` concurrency cap and `fetchmany(max_rows + 1)` truncation guard. |
| **6. Safe User-Facing Refusals** | `backend/app/agent/workflow.py` | Policy violations return structured refusal codes (`NON_SELECT_BLOCKED`, `MULTI_STATEMENT_BLOCKED`, `FORBIDDEN_CONSTRUCT`, `DISALLOWED_TABLE`, `PROMPT_INJECTION_BLOCKED`) without retrying or leaking stack traces. |
| **7. Secret Hygiene** | `.gitignore`, `.env.example`, `provider.py` | AI credentials stay server-side in `.env` (gitignored); `.env.example` holds only blank placeholders. |

---

## 2. Explicit Non-Features (Attack Surface Removed)

- No user-supplied database connection strings or arbitrary database integrations
- No file uploads, CSV ingestion endpoints, or raw code/Python execution
- No raw SQL execution API endpoint
- No authentication/OAuth surface required (read-only synthetic Guest Mode)
- No Neo4j/GraphDB or external RAG vector store endpoints
