"""Unit tests for semantic layer definitions and KPI math (including 1:N join fan-out prevention)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.db.executor import execute_safe_sql
from app.semantic.layer import get_allowed_schema, get_metrics_list
from app.semantic.normalizer import normalize_for_matching, normalize_text


def test_all_six_semantic_metrics_defined():
    metrics = {m["id"] for m in get_metrics_list()}
    assert metrics == {
        "gross_revenue",
        "net_revenue",
        "average_order_value",
        "return_rate",
        "delay_rate",
        "repeat_purchase_rate",
    }
    assert len(get_allowed_schema()) == 8


def test_net_revenue_prevents_join_fanout():
    # Compare naive join vs CTE pre-aggregated returns
    naive = execute_safe_sql("""
        SELECT SUM(o.net_amount_toman - COALESCE(r.refund_amount_toman, 0))
        FROM orders o LEFT JOIN returns r ON r.order_id = o.order_id
        WHERE o.status != 'cancelled'
    """).rows[0][0]
    cte = execute_safe_sql("""
        WITH rpo AS (
            SELECT order_id, SUM(refund_amount_toman) AS refunded_toman
            FROM returns WHERE return_status IN ('refunded', 'approved')
            GROUP BY order_id
        )
        SELECT SUM(o.net_amount_toman - COALESCE(r.refunded_toman, 0))
        FROM orders o LEFT JOIN rpo r ON r.order_id = o.order_id
        WHERE o.status != 'cancelled'
    """).rows[0][0]
    # Because multi-item returns exist, naive join inflates net_amount_toman; CTE must stay strictly lower/exact
    exact_orders = execute_safe_sql("SELECT SUM(net_amount_toman) FROM orders WHERE status != 'cancelled'").rows[0][0]
    exact_refunds = execute_safe_sql("SELECT SUM(refund_amount_toman) FROM returns WHERE return_status IN ('refunded','approved')").rows[0][0]
    assert cte == exact_orders - exact_refunds
    assert naive != cte


def test_persian_arabic_normalizer():
    assert normalize_text("فروش ماه گذشته چقدر بوده؟ ۱۲۳") == "فروش ماه گذشته چقدر بوده? 123"
    assert "کدام" in normalize_for_matching("كدام منطقه بیشترین تأخیر رو داشته؟")
