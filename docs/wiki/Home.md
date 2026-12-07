# DataPilot AI Wiki

Welcome to the **DataPilot AI** documentation wiki!  
**DataPilot AI** is a Persian-first (`fa` RTL / `en` LTR) bilingual agentic business intelligence analyst for **ParsKala Express (پارس‌کالا اکسپرس)** built on an audited MIT open-source core ([`predictivelabsai/FastBI`](https://github.com/predictivelabsai/FastBI), commit `e663188c90026118a769788c4e7ca5098c915721`).

---

## Wiki Navigation

- **[Quick Start & Installation](Quick-Start-and-Installation)** — Run locally in < 60 seconds (PowerShell, Bash, Docker, or dev hot-reload)
- **[How-to-Use Guide](How-to-Use-Guide)** — Walkthrough of Overview, AI Analyst, Follow-Ups, Data Explorer, and Evaluation UI
- **[LLM Provider Configuration](LLM-Provider-Configuration)** — Deterministic Demo Mode vs. OpenAI-compatible APIs (OpenAI/Groq/OpenRouter) and local Ollama
- **[Architecture & Workflow](Architecture-and-Workflow)** — System architecture, 7-stage finite-state analytical workflow, and Mermaid diagrams
- **[Semantic Layer & Data Dictionary](Semantic-Layer-and-Data-Dictionary)** — 8-table synthetic ParsKala Express warehouse, Toman (`IRT`) currency policy, and 6 formal KPIs
- **[SQL Security Firewall](SQL-Security-Firewall)** — Defense-in-depth AST validation (SQLGlot) + SQLite `mode=ro` + `set_authorizer` + 2.5s timeout
- **[Evaluation & Testing](Evaluation-and-Testing)** — 28-case reproducible benchmark, 13-case AST security battery, and 30 pytest tests
- **[Upstream Attribution & Interview Notes](Upstream-Attribution-and-Interview-Notes)** — FastBI MIT provenance and 5 core engineering decisions
