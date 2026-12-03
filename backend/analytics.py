"""Pure aggregation and deterministic operational insight functions."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from typing import Any

ERROR_RELATIVE_CHANGE_PERCENT = 50
ERROR_ABSOLUTE_CHANGE_POINTS = 0.2
LATENCY_RELATIVE_CHANGE_PERCENT = 50
HIGH_ERROR_RATE_PERCENT = 1.5
MIN_LATENCY_OBSERVATIONS = 4


def error_rate(errors: int, requests: int) -> float | None:
    return round((errors / requests) * 100, 4) if requests else None


def _date_range(records: list[dict[str, Any]]) -> tuple[str | None, str | None]:
    if not records:
        return None, None
    return records[0]["date"], records[-1]["date"]


def build_summary(records: list[dict[str, Any]], quality: dict[str, Any]) -> dict[str, Any]:
    requests = sum(record["requests"] for record in records)
    errors = sum(record["errors"] for record in records)
    cost = sum(record["cost_usd"] for record in records if record["cost_valid"])
    start, end = _date_range(records)
    return {
        "total_requests": requests,
        "total_errors": errors,
        "overall_error_rate": error_rate(errors, requests),
        "validated_total_cost": round(cost, 2),
        "services_represented": len({record["service"] for record in records}),
        "record_count": len(records),
        "date_range": {"start": start, "end": end},
        "data_quality_coverage": {
            "excluded_cost_records": sum(1 for record in records if not record["cost_valid"]),
            "records_with_missing_latency": sum(1 for record in records if record["p95_ms"] is None),
            "excluded_ambiguous_service_records": quality["ambiguous_service_records"],
            "missing_service_date_combinations": quality["missing_service_date_combinations"],
        },
    }


def build_trends(records: list[dict[str, Any]]) -> dict[str, Any]:
    days: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        days[record["date"]].append(record)
    daily = []
    for day in sorted(days):
        day_records = days[day]
        requests = sum(item["requests"] for item in day_records)
        errors = sum(item["errors"] for item in day_records)
        daily.append({
            "date": day,
            "requests": requests,
            "errors": errors,
            "error_rate": error_rate(errors, requests),
            "validated_cost": round(sum(item["cost_usd"] for item in day_records if item["cost_valid"]), 2),
            "p95_by_service": {item["service"]: item["p95_ms"] for item in day_records},
        })
    return {"daily": daily, "latency_note": "p95 values are service-specific daily measurements and are not combined into a global p95."}


def _period_metrics(records: list[dict[str, Any]], start: date, end: date) -> dict[str, Any]:
    selected = [item for item in records if start.isoformat() <= item["date"] <= end.isoformat()]
    requests = sum(item["requests"] for item in selected)
    errors = sum(item["errors"] for item in selected)
    latencies = [item["p95_ms"] for item in selected if item["p95_ms"] is not None]
    return {
        "records": len(selected),
        "observed_days": len({item["date"] for item in selected}),
        "requests": requests,
        "errors": errors,
        "error_rate": error_rate(errors, requests),
        "average_recorded_daily_p95": round(sum(latencies) / len(latencies), 2) if latencies else None,
        "latency_observations": len(latencies),
    }


def _relative_change(current: float | None, previous: float | None) -> float | None:
    if current is None or previous is None or previous == 0:
        return None
    return round(((current - previous) / previous) * 100, 2)


def _trend_for_service(records: list[dict[str, Any]], latest: date | None = None) -> dict[str, Any]:
    if not records:
        return {"status": "insufficient_data", "current_period": None, "previous_period": None, "relative_error_rate_change": None, "relative_latency_change": None}
    latest = latest or max(date.fromisoformat(item["date"]) for item in records)
    current_start = latest - timedelta(days=6)
    previous_end = current_start - timedelta(days=1)
    previous_start = previous_end - timedelta(days=6)
    current = _period_metrics(records, current_start, latest)
    previous = _period_metrics(records, previous_start, previous_end)
    current.update({"start": current_start.isoformat(), "end": latest.isoformat()})
    previous.update({"start": previous_start.isoformat(), "end": previous_end.isoformat()})
    error_change = _relative_change(current["error_rate"], previous["error_rate"])
    latency_change = _relative_change(current["average_recorded_daily_p95"], previous["average_recorded_daily_p95"])
    complete = current["observed_days"] == 7 and previous["observed_days"] == 7
    error_trigger = complete and error_change is not None and error_change >= ERROR_RELATIVE_CHANGE_PERCENT and current["error_rate"] - previous["error_rate"] >= ERROR_ABSOLUTE_CHANGE_POINTS
    latency_trigger = complete and current["latency_observations"] >= MIN_LATENCY_OBSERVATIONS and previous["latency_observations"] >= MIN_LATENCY_OBSERVATIONS and latency_change is not None and latency_change >= LATENCY_RELATIVE_CHANGE_PERCENT
    latest_rate_trigger = complete and current["error_rate"] is not None and current["error_rate"] >= HIGH_ERROR_RATE_PERCENT
    unknown = not complete or current["error_rate"] is None or previous["error_rate"] is None or (previous["error_rate"] == 0 and current["error_rate"] > 0) or current["latency_observations"] < MIN_LATENCY_OBSERVATIONS or previous["latency_observations"] < MIN_LATENCY_OBSERVATIONS or (previous["average_recorded_daily_p95"] == 0 and (current["average_recorded_daily_p95"] or 0) > 0)
    status = "deteriorating" if error_trigger or latency_trigger or latest_rate_trigger else "insufficient_data" if unknown else "stable"
    return {
        "status": status,
        "current_period": current,
        "previous_period": previous,
        "relative_error_rate_change": error_change,
        "error_rate_percentage_point_change": round(current["error_rate"] - previous["error_rate"], 4) if current["error_rate"] is not None and previous["error_rate"] is not None else None,
        "relative_latency_change": latency_change,
        "signals": {"error_increase": error_trigger, "latency_increase": latency_trigger, "high_error_rate": latest_rate_trigger},
    }


def build_service_performance(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        groups[record["service"]].append(record)
    result = []
    latest = max((date.fromisoformat(record["date"]) for record in records), default=None)
    for service, items in groups.items():
        items.sort(key=lambda item: item["date"])
        requests = sum(item["requests"] for item in items)
        errors = sum(item["errors"] for item in items)
        latest_with_latency = next((item for item in reversed(items) if item["p95_ms"] is not None), None)
        result.append({
            "service": service,
            "region": items[-1]["region"],
            "total_requests": requests,
            "total_errors": errors,
            "error_rate": error_rate(errors, requests),
            "latest_p95_ms": latest_with_latency["p95_ms"] if latest_with_latency else None,
            "latest_p95_date": latest_with_latency["date"] if latest_with_latency else None,
            "latest_observation_date": items[-1]["date"],
            "validated_total_cost": round(sum(item["cost_usd"] for item in items if item["cost_valid"]), 2),
            "performance_trend": _trend_for_service(items, latest),
            "data_coverage": {"record_count": len(items), "missing_latency": sum(item["p95_ms"] is None for item in items)},
        })
    return sorted(result, key=lambda item: item["service"])


def build_insights(records: list[dict[str, Any]], quality: dict[str, Any]) -> list[dict[str, Any]]:
    insights: list[dict[str, Any]] = []
    for service in build_service_performance(records):
        trend = service["performance_trend"]
        current = trend["current_period"]
        previous = trend["previous_period"]
        if not current or not previous or trend["status"] == "insufficient_data":
            continue
        error_trigger = trend["signals"]["error_increase"]
        latency_trigger = trend["signals"]["latency_increase"]
        latest_rate_trigger = trend["signals"]["high_error_rate"]
        if error_trigger or latency_trigger or latest_rate_trigger:
            severity = "Critical" if latest_rate_trigger or (error_trigger and latency_trigger) else "Warning"
            drivers = []
            if error_trigger:
                drivers.append(f"weighted error rate rose from {previous['error_rate']:.2f}% to {current['error_rate']:.2f}% ({trend['relative_error_rate_change']:+.1f}%, {trend['error_rate_percentage_point_change']:+.2f} percentage points)")
            if latency_trigger:
                drivers.append(f"average recorded daily p95 rose from {previous['average_recorded_daily_p95']:.0f} ms to {current['average_recorded_daily_p95']:.0f} ms ({trend['relative_latency_change']:+.1f}%)")
            if latest_rate_trigger and not error_trigger:
                drivers.append(f"latest seven-day error rate is {current['error_rate']:.2f}%")
            insights.append({
                "service": service["service"],
                "severity": severity,
                "title": f"{service['service']} requires attention",
                "explanation": f"{previous['start']}–{previous['end']} compared with {current['start']}–{current['end']}: " + "; ".join(drivers) + ".",
                "supporting_metrics": {"current_period": current, "previous_period": previous, "relative_error_rate_change": trend["relative_error_rate_change"], "relative_latency_change": trend["relative_latency_change"]},
                "suggested_investigation": "Review recent deployments, infrastructure utilization, and upstream dependencies. These are investigation signals, not confirmed root causes.",
            })
    if any(quality.get(field, 0) for field in ("ambiguous_service_records", "unverified_cost_adjustments", "missing_service_date_combinations", "conflicting_records", "invalid_records", "invalid_cost", "missing_cost")):
        insights.append({
            "service": None,
            "severity": "Informational",
            "title": "Data quality requires review",
            "explanation": "Some source records are excluded or partially excluded from validated aggregates.",
            "supporting_metrics": {"ambiguous_service_records": quality["ambiguous_service_records"], "unverified_cost_adjustments": quality["unverified_cost_adjustments"], "missing_service_date_combinations": quality["missing_service_date_combinations"], "conflicting_records": quality.get("conflicting_records", 0)},
            "suggested_investigation": "Confirm the ambiguous service identity and the negative cost adjustment before treating affected totals as complete.",
        })
    order = {"Critical": 0, "Warning": 1, "Informational": 2}
    return sorted(insights, key=lambda item: (order[item["severity"]], item["service"] or ""))
