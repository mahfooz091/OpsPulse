"""Load, validate, clean, and filter the supplied service usage dataset."""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from copy import deepcopy
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

EXPECTED_SERVICES = (
    "auth-api",
    "payments-api",
    "search",
    "notifications",
    "reports",
    "media-resize",
    "web-gateway",
    "ledger",
)
REQUIRED_FIELDS = ("date", "service", "requests", "errors")
DATA_PATH = Path(__file__).resolve().parents[1] / "service-usage.json"


def parse_iso_date(value: str) -> date:
    """Parse a strict ISO date and return a client-safe validation error."""
    try:
        if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            raise ValueError("Invalid date format")
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError) as error:
        raise ValueError("Dates must use YYYY-MM-DD format.") from error


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _record_key(record: dict[str, Any]) -> str:
    return json.dumps(record, sort_keys=True, separators=(",", ":"), default=str)


def _audit_value(value: Any) -> Any:
    """Keep source values inspectable without emitting invalid JSON numbers."""
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if isinstance(value, dict):
        return {key: _audit_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_audit_value(item) for item in value]
    return value


def _source_dates(raw_records: list[dict[str, Any]]) -> tuple[date | None, date | None]:
    dates: list[date] = []
    for record in raw_records:
        if not isinstance(record, dict):
            continue
        try:
            dates.append(parse_iso_date(record.get("date")))
        except ValueError:
            continue
    return (min(dates), max(dates)) if dates else (None, None)


def process_records(raw_records: list[dict[str, Any]]) -> dict[str, Any]:
    """Create a validated read model while retaining an audit trail of issues.

    A bad cost or absent latency does not discard an otherwise usable traffic row.
    Service identities outside the exact expected names are deliberately excluded
    from service aggregates rather than guessed from case or position.
    """
    seen: set[str] = set()
    records: list[dict[str, Any]] = []
    issues: list[dict[str, Any]] = []
    counters: Counter[str] = Counter()

    # Distinct rows for the same exact service and day cannot be safely summed
    # without knowing whether they are corrections or independent observations.
    pairs: dict[tuple[str, str], set[str]] = {}
    for raw in raw_records:
        if isinstance(raw, dict) and isinstance(raw.get("date"), str) and raw.get("service") in EXPECTED_SERVICES:
            pair = (raw["date"], raw["service"])
            pairs.setdefault(pair, set()).add(_record_key(raw))
    conflicts = {pair for pair, variants in pairs.items() if len(variants) > 1}

    for index, raw in enumerate(raw_records):
        if not isinstance(raw, dict):
            counters["invalid_records"] += 1
            issues.append({"row": index, "type": "invalid_record", "message": "Record is not an object."})
            continue

        key = _record_key(raw)
        if key in seen:
            counters["duplicates_removed"] += 1
            issues.append({"row": index, "type": "exact_duplicate", "message": "Exact duplicate excluded."})
            continue
        seen.add(key)

        if isinstance(raw.get("date"), str) and isinstance(raw.get("service"), str) and (raw["date"], raw["service"]) in conflicts:
            counters["conflicting_records"] += 1
            issues.append({"row": index, "date": raw["date"], "service": raw["service"], "type": "conflicting_service_date", "record": _audit_value(raw), "message": "Conflicting source rows for this service and date are excluded pending review."})
            continue

        missing = [field for field in REQUIRED_FIELDS if field not in raw]
        if missing:
            counters["invalid_records"] += 1
            issues.append({"row": index, "type": "missing_required_field", "message": f"Missing: {', '.join(missing)}."})
            continue

        try:
            record_date = parse_iso_date(raw["date"])
        except ValueError:
            counters["invalid_records"] += 1
            issues.append({"row": index, "type": "invalid_date", "message": "Invalid date excluded."})
            continue

        service = raw["service"]
        if not isinstance(service, str) or service not in EXPECTED_SERVICES:
            counters["ambiguous_service_records"] += 1
            issues.append({
                "row": index,
                "date": raw["date"],
                "service": service,
                "type": "ambiguous_service_identity",
                "record": _audit_value(raw),
                "message": "Service identity does not exactly match the validated service list; excluded from aggregates.",
            })
            continue

        invalid_fields: list[str] = []
        if not _is_number(raw["requests"]) or raw["requests"] < 0 or int(raw["requests"]) != raw["requests"]:
            invalid_fields.append("requests")
        if not _is_number(raw["errors"]) or raw["errors"] < 0 or int(raw["errors"]) != raw["errors"]:
            invalid_fields.append("errors")
        if _is_number(raw["requests"]) and _is_number(raw["errors"]) and raw["errors"] > raw["requests"]:
            invalid_fields.append("errors_exceed_requests")
        if invalid_fields:
            counters["invalid_records"] += 1
            issues.append({"row": index, "type": "invalid_core_fields", "message": f"Excluded: {', '.join(invalid_fields)}."})
            continue

        region = raw.get("region")
        if not isinstance(region, str) or not region.strip():
            counters["missing_or_invalid_region"] += 1
            issues.append({"row": index, "date": raw["date"], "service": service, "type": "missing_or_invalid_region", "message": "Region is unavailable; traffic values are retained."})
            region = None

        latency = raw.get("p95_ms")
        if latency is None:
            counters["missing_latency"] += 1
            issues.append({"row": index, "date": raw["date"], "service": service, "type": "missing_latency", "message": "Latency is unavailable; traffic values are retained."})
        elif not _is_number(latency) or latency < 0:
            counters["invalid_latency"] += 1
            latency = None
            issues.append({"row": index, "type": "invalid_latency", "message": "Latency excluded from latency calculations."})

        cost = raw.get("cost_usd")
        cost_valid = _is_number(cost) and cost >= 0
        if cost is None:
            counters["missing_cost"] += 1
            issues.append({"row": index, "date": raw["date"], "service": service, "type": "missing_cost", "message": "Cost is unavailable and excluded from validated totals; traffic values are retained."})
        elif not _is_number(cost):
            counters["invalid_cost"] += 1
            issues.append({"row": index, "type": "invalid_cost", "message": "Cost excluded from validated totals."})
        elif cost < 0:
            counters["unverified_cost_adjustments"] += 1
            issues.append({
                "row": index,
                "date": raw["date"],
                "service": service,
                "value": cost,
                "type": "unverified_cost_adjustment",
                "message": "Negative cost preserved as a possible credit or data-entry error, but excluded from validated totals.",
            })
        if raw["requests"] == 0:
            counters["zero_request_records"] += 1

        records.append({
            "date": record_date.isoformat(),
            "service": service,
            "region": region.strip() if region else None,
            "requests": int(raw["requests"]),
            "errors": int(raw["errors"]),
            "p95_ms": latency,
            "cost_usd": float(cost) if _is_number(cost) else None,
            "cost_valid": cost_valid,
        })

    records.sort(key=lambda item: (item["date"], item["service"]))
    source_start, source_end = _source_dates(raw_records)
    present = {(record["date"], record["service"]) for record in records}
    missing_combinations: list[dict[str, str]] = []
    if source_start and source_end:
        cursor = source_start
        while cursor <= source_end:
            for service in EXPECTED_SERVICES:
                pair = (cursor.isoformat(), service)
                if pair not in present:
                    missing_combinations.append({"date": pair[0], "service": pair[1]})
            cursor += timedelta(days=1)

    quality = {
        "source_records": len(raw_records),
        "validated_records": len(records),
        "duplicates_removed": counters["duplicates_removed"],
        "invalid_records": counters["invalid_records"],
        "missing_or_invalid_region": counters["missing_or_invalid_region"],
        "conflicting_records": counters["conflicting_records"],
        "conflicting_service_dates": len(conflicts),
        "missing_latency": counters["missing_latency"],
        "invalid_latency": counters["invalid_latency"],
        "unverified_cost_adjustments": counters["unverified_cost_adjustments"],
        "invalid_cost": counters["invalid_cost"],
        "missing_cost": counters["missing_cost"],
        "ambiguous_service_records": counters["ambiguous_service_records"],
        "zero_request_records": counters["zero_request_records"],
        "missing_service_date_combinations": len(missing_combinations),
        "missing_combinations": missing_combinations,
        "issues": issues,
        "coverage_start": source_start.isoformat() if source_start else None,
        "coverage_end": source_end.isoformat() if source_end else None,
    }
    return {"records": records, "quality": quality}


def load_dataset(path: Path = DATA_PATH) -> dict[str, Any]:
    with path.open(encoding="utf-8") as source:
        raw_records = json.load(source)
    if not isinstance(raw_records, list):
        raise ValueError("The service usage source must be a JSON array.")
    return process_records(raw_records)


def filter_records(
    records: list[dict[str, Any]],
    service: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    search: str | None = None,
) -> list[dict[str, Any]]:
    start = parse_iso_date(start_date) if start_date else None
    end = parse_iso_date(end_date) if end_date else None
    if start and end and start > end:
        raise ValueError("start_date cannot be after end_date.")
    if service and service not in EXPECTED_SERVICES:
        raise ValueError("service must be one of the validated services.")
    needle = search.strip().lower() if search else ""
    return [
        deepcopy(record)
        for record in records
        if (not service or record["service"] == service)
        and (not start or record["date"] >= start.isoformat())
        and (not end or record["date"] <= end.isoformat())
        and (not needle or needle in record["service"].lower())
    ]
