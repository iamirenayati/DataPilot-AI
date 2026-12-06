"""Database-level read-only SQLite executor with authorizer, timeout, and concurrency bounds."""
from __future__ import annotations

import sqlite3
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.security.sql_validator import ALLOWED_FUNCTIONS, validate_sql
from app.semantic.layer import get_allowed_schema

_SEMAPHORE = threading.Semaphore(settings.max_concurrent_queries)

# SQLite authorizer action codes (subset of sqlite3 constants)
_SQLITE_READ = getattr(sqlite3, "SQLITE_READ", 20)
_SQLITE_SELECT = getattr(sqlite3, "SQLITE_SELECT", 21)
_SQLITE_FUNCTION = getattr(sqlite3, "SQLITE_FUNCTION", 31)

_EXTRA_SQLITE_FUNCTIONS = frozenset({
    "count", "sum", "avg", "min", "max", "total", "group_concat",
    "round", "abs", "coalesce", "ifnull", "nullif", "iif", "typeof",
    "lower", "upper", "trim", "ltrim", "rtrim", "length", "substr", "instr", "replace",
    "date", "time", "datetime", "strftime", "julianday",
    "row_number", "rank", "dense_rank", "like", "unicode",
})


class QueryExecutionError(Exception):
    def __init__(self, code: str, message_en: str, message_fa: str):
        super().__init__(message_en)
        self.code = code
        self.message_en = message_en
        self.message_fa = message_fa


@dataclass
class ExecutionResult:
    columns: list[str]
    rows: list[list[Any]]
    row_count: int
    truncated: bool
    execution_ms: float
    tables_used: list[str]
    safe_sql: str


def _make_authorizer(allowed_tables: set[str]):
    allowed_funcs = ALLOWED_FUNCTIONS | _EXTRA_SQLITE_FUNCTIONS

    def authorizer(action: int, arg1: str | None, arg2: str | None, db_name: str | None, source: str | None) -> int:
        if action == _SQLITE_SELECT:
            return sqlite3.SQLITE_OK
        if action == _SQLITE_READ:
            # Allow reading columns strictly from allowlisted tables or ephemeral CTE/subquery scans (arg1 == "")
            if arg1 and arg1.lower() in allowed_tables:
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY
        if action == _SQLITE_FUNCTION:
            if arg2 and arg2.lower() in allowed_funcs:
                return sqlite3.SQLITE_OK
            if arg1 and arg1.lower() in allowed_funcs:
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_DENY

    return authorizer


def execute_safe_sql(
    sql: str,
    db_path: str | Path | None = None,
    max_rows: int | None = None,
    timeout_seconds: float | None = None,
) -> ExecutionResult:
    """Validate via AST, then execute on a strict read-only SQLite connection."""
    validation = validate_sql(sql, max_rows=max_rows)
    if not validation.ok or not validation.safe_sql:
        raise QueryExecutionError(
            validation.rejection_code or "POLICY_REJECTED",
            validation.message_en,
            validation.message_fa,
        )

    target_db = Path(db_path or settings.db_path)
    if not target_db.exists():
        raise QueryExecutionError(
            "DATABASE_MISSING",
            "Synthetic database is not initialized.",
            "پایگاه‌داده مصنوعی یافت نشد.",
        )

    cap = max_rows or settings.max_query_rows
    timeout = timeout_seconds or settings.query_timeout_seconds
    allowed_tables = set(get_allowed_schema().keys())

    acquired = _SEMAPHORE.acquire(timeout=2.0)
    if not acquired:
        raise QueryExecutionError(
            "CONCURRENCY_LIMIT",
            "Server is busy processing other analytical queries. Please retry.",
            "سرور در حال پردازش هم‌زمان پرس‌وجوهای دیگر است؛ لطفاً لحظاتی دیگر تلاش کنید.",
        )

    conn: sqlite3.Connection | None = None
    try:
        # Step 1: Open in strict read-only URI mode
        uri = f"file:{target_db.resolve().as_posix()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=2.0, check_same_thread=False)
        conn.execute("PRAGMA query_only = ON")
        conn.execute("PRAGMA temp_store = MEMORY")

        # Step 2: Enforce DB-level authorizer after setup PRAGMAs
        conn.set_authorizer(_make_authorizer(allowed_tables))

        # Step 3: Enforce execution time limit via progress handler
        start = time.perf_counter()
        deadline = start + timeout

        def _progress_check() -> int:
            return 1 if time.perf_counter() > deadline else 0

        conn.set_progress_handler(_progress_check, 10000)

        cur = conn.execute(validation.safe_sql)
        cols = [d[0] for d in cur.description] if cur.description else []
        fetched = cur.fetchmany(cap + 1)
        truncated = len(fetched) > cap
        rows = [list(r) for r in fetched[:cap]]
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)

        return ExecutionResult(
            columns=cols,
            rows=rows,
            row_count=len(rows),
            truncated=truncated,
            execution_ms=elapsed_ms,
            tables_used=validation.tables_used,
            safe_sql=validation.safe_sql,
        )
    except sqlite3.OperationalError as exc:
        msg = str(exc).lower()
        if "interrupted" in msg:
            raise QueryExecutionError(
                "QUERY_TIMEOUT",
                f"Query exceeded the {timeout:.1f}s execution timeout.",
                f"اجرای پرس‌وجو از سقف زمانی مجاز ({timeout:.1f} ثانیه) فراتر رفت.",
            ) from exc
        if "not authorized" in msg:
            raise QueryExecutionError(
                "AUTHORIZER_DENIED",
                "Database authorizer blocked an unauthorized operation.",
                "لایه محافظ پایگاه‌داده عملیات غیرمجاز را مسدود کرد.",
            ) from exc
        raise QueryExecutionError(
            "SQL_RUNTIME_ERROR",
            f"SQL execution failed: {exc}",
            "خطا در اجرای پرس‌وجوی SQL روی پایگاه‌داده رخ داد.",
        ) from exc
    except sqlite3.Error as exc:
        raise QueryExecutionError(
            "SQL_RUNTIME_ERROR",
            f"Database error: {exc}",
            "خطای پایگاه‌داده هنگام اجرای پرس‌وجو رخ داد.",
        ) from exc
    finally:
        if conn is not None:
            conn.close()
        _SEMAPHORE.release()
