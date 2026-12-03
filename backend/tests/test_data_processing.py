import pytest

from backend.analytics import build_summary
from backend.data_processing import filter_records, load_dataset, parse_iso_date, process_records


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


@pytest.mark.parametrize("field,value", [("requests", float("nan")), ("requests", float("inf")), ("requests", 3.5), ("errors", -1), ("errors", 101), ("requests", "100")])
def test_invalid_traffic_is_excluded(field, value):
    result = process_records([record(**{field: value})])
    assert result["records"] == []
    assert result["quality"]["invalid_records"] == 1


@pytest.mark.parametrize("field", ["p95_ms", "cost_usd"])
@pytest.mark.parametrize("value", [float("nan"), float("inf"), "invalid"])
def test_invalid_optional_number_does_not_remove_traffic(field, value):
    result = process_records([record(**{field: value})])
    assert result["records"][0]["requests"] == 100
    assert result["records"][0][field] is None


def test_conflicting_service_dates_are_quarantined():
    result = process_records([record(), record(requests=101)])
    assert not result["records"]
    assert result["quality"]["conflicting_records"] == 2
    assert result["quality"]["conflicting_service_dates"] == 1
    assert {issue["type"] for issue in result["quality"]["issues"]} == {"conflicting_service_date"}


def test_loader_reports_missing_file_and_malformed_json(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_dataset(tmp_path / "missing.json")
    source = tmp_path / "bad.json"
    source.write_text("{invalid", encoding="utf-8")
    with pytest.raises(ValueError):
        load_dataset(source)


def test_sorting_and_missing_service_dates():
    result = process_records([record(date="2026-10-02"), record(date="2026-10-01")])
    assert [row["date"] for row in result["records"]] == ["2026-10-01", "2026-10-02"]
    assert result["quality"]["missing_service_date_combinations"] == 14


def test_missing_region_preserves_traffic():
    source = record()
    del source["region"]
    result = process_records([source])
    assert result["records"][0]["region"] is None
    assert result["records"][0]["requests"] == 100
    assert result["quality"]["missing_or_invalid_region"] == 1
