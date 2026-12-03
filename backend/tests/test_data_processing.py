import pytest

from backend.analytics import build_summary
from backend.data_processing import filter_records, parse_iso_date, process_records


def record(**overrides):
    base = {
        "date": "2026-10-01", "service": "auth-api", "region": "ap-south-1",
        "requests": 100, "errors": 2, "p95_ms": 80, "cost_usd": 2.5,
    }
    return {**base, **overrides}


def test_exact_duplicate_is_removed_without_inflating_totals():
    result = process_records([record(), record()])
    assert len(result["records"]) == 1
    assert result["quality"]["duplicates_removed"] == 1


def test_null_latency_is_preserved_but_counted():
    result = process_records([record(p95_ms=None)])
    assert result["records"][0]["p95_ms"] is None
    assert result["quality"]["missing_latency"] == 1


def test_negative_cost_is_preserved_and_excluded_from_validated_cost():
    result = process_records([record(cost_usd=-2.5)])
    assert result["records"][0]["cost_usd"] == -2.5
    assert result["records"][0]["cost_valid"] is False
    assert result["quality"]["unverified_cost_adjustments"] == 1


def test_ambiguous_service_is_not_guessed_or_aggregated():
    result = process_records([record(service="Payments-API")])
    assert result["records"] == []
    assert result["quality"]["ambiguous_service_records"] == 1


@pytest.mark.parametrize("field, counter, issue", [
    ("p95_ms", "missing_latency", "missing_latency"),
    ("cost_usd", "missing_cost", "missing_cost"),
])
def test_missing_optional_field_keeps_traffic_and_is_reported(field, counter, issue):
    source = record()
    del source[field]
    result = process_records([source])
    cleaned = result["records"][0]
    assert cleaned[field] is None
    assert (cleaned["requests"], cleaned["errors"]) == (100, 2)
    assert result["quality"][counter] == 1
    assert any(item["type"] == issue for item in result["quality"]["issues"])
    summary = build_summary(result["records"], result["quality"])
    assert (summary["total_requests"], summary["total_errors"]) == (100, 2)
    if field == "cost_usd":
        assert cleaned["cost_valid"] is False
        assert summary["validated_total_cost"] == 0
        assert summary["data_quality_coverage"]["excluded_cost_records"] == 1


@pytest.mark.parametrize("value", ["2026-1-1", "2026-10-1", "2026-02-30", "20261001", "2026-10-01 "])
def test_invalid_date_formats_are_rejected(value):
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        parse_iso_date(value)
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        filter_records([], start_date=value)


def test_strict_valid_date_and_inverted_range():
    assert parse_iso_date("2026-10-01").isoformat() == "2026-10-01"
    with pytest.raises(ValueError, match="cannot be after"):
        filter_records([], start_date="2026-10-30", end_date="2026-10-01")
