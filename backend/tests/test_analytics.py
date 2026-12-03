from datetime import date, timedelta

from backend.analytics import build_insights, build_service_performance, build_summary, error_rate
from backend.data_processing import filter_records, load_dataset, process_records


def test_overall_error_rate_is_weighted_by_requests_not_average_of_percentages():
    records = [
        {"date": "2026-10-01", "service": "auth-api", "requests": 1000, "errors": 10, "p95_ms": 90, "cost_usd": 1, "cost_valid": True},
        {"date": "2026-10-02", "service": "auth-api", "requests": 10, "errors": 5, "p95_ms": 90, "cost_usd": 1, "cost_valid": True},
    ]
    summary = build_summary(records, {"ambiguous_service_records": 0, "missing_service_date_combinations": 0})
    assert summary["overall_error_rate"] == 1.4851
    assert error_rate(15, 1010) != 25.5


def usage_records(days):
    return [{"date": (date(2026, 10, 1) + timedelta(days=day)).isoformat(), "service": "search",
             "region": "ap-south-1", "requests": 1000, "errors": 5 if day < 7 else 30,
             "p95_ms": 100 if day < 7 else 200, "cost_usd": 1} for day in days]


def test_incomplete_periods_do_not_produce_misleading_insights():
    for days in ([13], range(7), list(range(7)) + list(range(8, 14))):
        data = process_records(usage_records(days))
        service = build_service_performance(data["records"])[0]
        assert service["performance_trend"]["status"] == "insufficient_data"
        assert not any(item["service"] == "search" for item in build_insights(data["records"], data["quality"]))


def test_complete_periods_use_same_rules_for_insight_and_table():
    data = process_records(usage_records(range(14)))
    service = build_service_performance(data["records"])[0]
    assert service["performance_trend"]["status"] == "deteriorating"
    assert any(item["service"] == "search" and item["severity"] == "Critical" for item in build_insights(data["records"], data["quality"]))


def test_real_data_finds_search_and_one_day_filter_does_not_claim_seven_day_trend():
    data = load_dataset()
    insights = build_insights(data["records"], data["quality"])
    assert any(item["service"] == "search" and item["severity"] == "Critical" for item in insights)
    selected = filter_records(data["records"], service="search", start_date="2026-10-30", end_date="2026-10-30")
    assert build_service_performance(selected)[0]["performance_trend"]["status"] == "insufficient_data"
    assert not any(item["service"] == "search" for item in build_insights(selected, data["quality"]))


def test_zero_requests_and_zero_baseline_are_not_reported_as_stable():
    assert error_rate(0, 0) is None
    source = usage_records(range(14))
    for item in source:
        item["errors"] = 0 if item["date"] < "2026-10-08" else 1
        item["p95_ms"] = 100
    data = process_records(source)
    trend = build_service_performance(data["records"])[0]["performance_trend"]
    assert trend["relative_error_rate_change"] is None
    assert trend["status"] == "insufficient_data"


def test_latest_available_latency_skips_null_and_no_warning_case():
    source = usage_records(range(14))
    for item in source:
        item["errors"] = 5
        item["p95_ms"] = 100
    source[-1]["p95_ms"] = None
    data = process_records(source)
    service = build_service_performance(data["records"])[0]
    assert service["latest_p95_ms"] == 100
    assert service["performance_trend"]["status"] == "stable"
    assert not any(item["service"] == "search" for item in build_insights(data["records"], data["quality"]))
