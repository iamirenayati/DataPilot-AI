"""DataPilot AI configuration settings."""
from __future__ import annotations

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent
DEFAULT_DB_PATH = BACKEND_DIR / "data" / "datapilot_synthetic.sqlite"
DEFAULT_METRICS_PATH = BACKEND_DIR / "app" / "semantic" / "metrics.yaml"
DEFAULT_EVAL_REPORT_PATH = BACKEND_DIR / "evals" / "latest_report.json"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "DataPilot AI"
    app_version: str = "1.0.0"
    company_name_fa: str = "پارس‌کالا اکسپرس"
    company_name_en: str = "ParsKala Express"
    demo_reference_date: str = "2026-03-31"
    currency_code: str = "IRT"

    db_path: str = str(DEFAULT_DB_PATH)
    metrics_path: str = str(DEFAULT_METRICS_PATH)
    eval_report_path: str = str(DEFAULT_EVAL_REPORT_PATH)

    # Read-only execution guardrails
    max_query_rows: int = 500
    query_timeout_seconds: float = 2.5
    max_concurrent_queries: int = 4
    max_sql_chars: int = 4000

    # Optional OpenAI-compatible or Ollama LLM configuration
    llm_provider: str = ""  # "", "openai_compatible", or "ollama"
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    ollama_base_url: str = ""
    ollama_model: str = "qwen2.5:7b-instruct"

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000"

    @property
    def execution_mode(self) -> str:
        if self.llm_provider == "ollama" and self.ollama_base_url:
            return "llm_ollama"
        if self.llm_api_key and self.llm_base_url and self.llm_model:
            return "llm_openai_compatible"
        if self.ollama_base_url and self.llm_model:
            return "llm_ollama"
        return "demo_deterministic"


settings = Settings()
