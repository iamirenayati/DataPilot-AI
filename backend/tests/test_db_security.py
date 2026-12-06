"""Integration tests for database-level read-only isolation, authorizer, and timeout."""
import sqlite3
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.db.executor import QueryExecutionError, _make_authorizer, execute_safe_sql
from app.semantic.layer import get_allowed_schema


def test_readonly_execution_returns_orders():
    res = execute_safe_sql("SELECT COUNT(*) AS cnt FROM orders")
    assert res.row_count == 1
    assert res.rows[0][0] == 7200
    assert "orders" in res.tables_used


def test_authorizer_blocks_sqlite_master_and_writes():
    auth = _make_authorizer(set(get_allowed_schema().keys()))
    assert auth(sqlite3.SQLITE_READ, "orders", "order_id", "main", None) == sqlite3.SQLITE_OK
    assert auth(sqlite3.SQLITE_READ, "sqlite_master", "name", "main", None) == sqlite3.SQLITE_DENY
    assert auth(sqlite3.SQLITE_INSERT, "orders", None, "main", None) == sqlite3.SQLITE_DENY
    assert auth(sqlite3.SQLITE_DROP_TABLE, "orders", None, "main", None) == sqlite3.SQLITE_DENY


def test_progress_handler_timeout_enforced():
    # Heavy cross-join designed to trigger timeout if timeout is tiny
    heavy_sql = """
    SELECT COUNT(*)
    FROM orders a
    CROSS JOIN orders b
    """
    with pytest.raises(QueryExecutionError) as exc:
        execute_safe_sql(heavy_sql, timeout_seconds=0.001)
    assert exc.value.code == "QUERY_TIMEOUT"
