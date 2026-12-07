# SQL Security Firewall

Model-generated SQL is treated as **untrusted code**. Security is enforced deterministically in Python and SQLite C-engine hooks — never by LLM prompts alone.

---

## Defense-in-Depth Layers

```mermaid
flowchart TD
    Q["Untrusted Candidate SQL"] --> L1["Layer 1: Length (<=4000 chars), Single Statement, Dangerous Keyword Guard"]
    L1 --> L2["Layer 2: SQLGlot SQLite AST Parse (SELECT / non-recursive WITH / UNION only)"]
    L2 --> L3["Layer 3: Allowlist Check (8 Tables, Columns, Safe Functions, LIMIT <=500)"]
    L3 --> L4["Layer 4: SQLite URI ?mode=ro + PRAGMA query_only=ON"]
    L4 --> L5["Layer 5: conn.set_authorizer (SELECT/READ on 8 tables + safe functions only)"]
    L5 --> L6["Layer 6: conn.set_progress_handler (2.5s deadline) + Concurrency Semaphore (4)"]
    L6 --> RES["Safe Tabular Output"]
```

### What Is Blocked?
- Multi-statement payloads (`SELECT 1; DROP TABLE orders;`)
- All DDL/DML/Admin statements (`DROP`, `DELETE`, `INSERT`, `UPDATE`, `ALTER`, `CREATE`, `PRAGMA`, `ATTACH`, `DETACH`, `VACUUM`)
- System catalog & file-access functions (`sqlite_master`, `sqlite_schema`, `load_extension`, `randomblob`, `readfile`, `writefile`)
- Recursive CTE denial-of-service (`WITH RECURSIVE ...`)
- Cross-database qualifiers (`main.orders`) and unapproved tables/columns
- Unbounded result dumps (`LIMIT` clamped to `<= 500`) and long-running Cartesian joins (`2.5s` progress handler interrupt)
