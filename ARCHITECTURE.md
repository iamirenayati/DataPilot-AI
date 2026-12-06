# Architecture — DataPilot AI

DataPilot AI separates **untrusted natural-language/SQL planning** from **deterministic AST security validation**, **read-only SQLite execution**, and **SQL-grounded chart rendering**.

---

## 1. High-Level System Architecture

```mermaid
flowchart LR
    UI["React + TypeScript Bilingual UI<br/>(Persian RTL / English LTR)"] -->|REST JSON| API["FastAPI Backend<br/>(/api/overview, /api/analyst/query, /api/explorer/*)"]
    API --> WF["7-Stage Finite-State Analytical Agent"]
    WF -->|Demo Mode| DP["Deterministic Bilingual Planner<br/>(Persian/English Normalizer + Semantic YAML)"]
    WF -->|Optional Key / Ollama| LLM["OpenAI-Compatible / Ollama Adapter"]
    DP --> VAL["SQLGlot AST Security Firewall"]
    LLM --> VAL
    VAL -->|Validated SELECT + LIMIT| EXEC["Read-Only SQLite Executor<br/>(mode=ro + query_only + set_authorizer + 2.5s timeout)"]
    EXEC -->|Raw Rows| MAP["Grounded Chart Mapper & Verifier"]
    EXEC -->|Raw Rows| SUM["Factual Bilingual Summarizer"]
    MAP --> API
    SUM --> API
```

---

## 2. Explicit 7-Stage Analytical Workflow

```mermaid
stateDiagram-v2
    [*] --> interpret_intent: User Question + Context
    interpret_intent --> refused: Prompt Injection / Raw DDL-DML
    interpret_intent --> unsupported: Out-of-Schema Request
    interpret_intent --> clarification_needed: Ambiguous Phrasing
    interpret_intent --> retrieve_context: Valid Analytical Intent
    retrieve_context --> plan_and_generate_sql: Semantic YAML + Synonyms
    plan_and_generate_sql --> validate_sql: Candidate SQLite Query
    validate_sql --> refused: AST Policy Violation (No Retries)
    validate_sql --> execute_sql: Safe Read-Only AST
    execute_sql --> plan_and_generate_sql: Bounded Retry (<=2, LLM Runtime Error Only)
    execute_sql --> ground_and_visualize: Executed Rows
    ground_and_visualize --> summarize_grounded: Verified ChartSpec
    summarize_grounded --> [*]
```

---

## 3. Multi-Layer SQL Security Pipeline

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
