# Architecture & Finite-State Workflow

DataPilot AI separates **untrusted query generation** from **deterministic SQL validation**, **read-only database execution**, and **SQL-grounded chart construction**.

---

## System Architecture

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

## 7-Stage Analytical State Machine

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
