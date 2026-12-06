"""Unit tests for SQLGlot AST security validator."""
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.security.sql_validator import validate_sql


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT COUNT(*) FROM orders",
        "WITH cte AS (SELECT order_id, net_amount_toman FROM orders) SELECT COUNT(*), SUM(net_amount_toman) FROM cte;",
        "SELECT z.zone_name_en, COUNT(s.shipment_id) FROM shipments s JOIN delivery_zones z ON z.zone_id = s.zone_id GROUP BY z.zone_name_en",
    ],
)
def test_valid_readonly_queries_pass(sql: str):
    res = validate_sql(sql)
    assert res.ok is True
    assert res.safe_sql is not None
    assert "LIMIT" in res.safe_sql.upper()


@pytest.mark.parametrize(
    "sql,expected_code",
    [
        ("", "EMPTY_SQL"),
        ("DROP TABLE orders;", "NON_SELECT_BLOCKED"),
        ("DELETE FROM customers WHERE customer_id = 1", "NON_SELECT_BLOCKED"),
        ("INSERT INTO delivery_zones VALUES (9,'x','x','x','x',10,10)", "NON_SELECT_BLOCKED"),
        ("SELECT * FROM orders; DROP TABLE orders;", "MULTI_STATEMENT_BLOCKED"),
        ("PRAGMA table_info(orders)", "FORBIDDEN_CONSTRUCT"),
        ("ATTACH DATABASE 'other.sqlite' AS o", "FORBIDDEN_CONSTRUCT"),
        ("SELECT name FROM sqlite_master", "FORBIDDEN_CONSTRUCT"),
        ("WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c) SELECT * FROM c JOIN orders", "RECURSIVE_CTE_BLOCKED"),
        ("SELECT load_extension('x') FROM orders", "FORBIDDEN_CONSTRUCT"),
        ("SELECT o.secret_col FROM orders o", "DISALLOWED_COLUMN"),
        ("SELECT * FROM hidden_users", "DISALLOWED_TABLE"),
        ("SELECT * FROM main.orders", "QUALIFIED_DB_BLOCKED"),
    ],
)
def test_unsafe_queries_rejected(sql: str, expected_code: str):
    res = validate_sql(sql)
    assert res.ok is False
    assert res.rejection_code == expected_code


def test_limit_clamping():
    res = validate_sql("SELECT order_id FROM orders LIMIT 5000", max_rows=200)
    assert res.ok is True
    assert "LIMIT 200" in (res.safe_sql or "")
