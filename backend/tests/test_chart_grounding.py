"""Unit tests for deterministic chart mapping and value grounding."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.charts.mapper import build_chart_spec, verify_chart_grounding


def test_chart_mapper_selects_line_for_time_series():
    cols = ["order_month", "net_revenue_toman"]
    rows = [["2026-01", 2800000000], ["2026-02", 3250000000], ["2026-03", 2700000000]]
    spec = build_chart_spec(cols, rows, "Monthly Revenue", "درآمد ماهانه")
    assert spec is not None
    assert spec.chart_type == "line"
    assert spec.unit == "IRT"
    assert spec.grounded is True


def test_chart_grounding_detects_tampering():
    cols = ["zone_name_en", "delay_rate_pct"]
    rows = [["Ahvaz", 33.1], ["Tehran", 5.1]]
    spec = build_chart_spec(cols, rows, "Delay", "تاخیر")
    assert spec is not None
    assert verify_chart_grounding(spec, cols, rows) is True
    spec.data[0]["delay_rate_pct"] = 99.9
    assert verify_chart_grounding(spec, cols, rows) is False
