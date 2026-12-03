"""HTTP integration and independent reconciliation against the source file."""
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def independent_source_totals():
    source = json.loads((Path(__file__).resolve().parents[2] / "service-usage.json").read_text())
    seen = set()
    rows = []
    duplicates = 0
    for row in source:
        key = json.dumps(row, sort_keys=True)
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)
        if row["service"] != "Payments-API":
            rows.append(row)
    return source, rows, duplicates


def test_source_statistics_and_every_aggregate_against_independent_calculation(client):
    source, rows, duplicates = independent_source_totals()
    quality = client.get("/api/data-quality").json()
    summary = client.get("/api/summary").json()
    assert (len(source), duplicates, len(rows)) == (241, 1, 239)
    assert (quality["source_records"], quality["duplicates_removed"], quality["validated_records"]) == (241, 1, 239)
    assert (quality["missing_latency"], quality["unverified_cost_adjustments"], quality["ambiguous_service_records"], quality["missing_service_date_combinations"]) == (2, 1, 1, 1)
    assert next(issue for issue in quality["issues"] if issue["type"] == "ambiguous_service_identity")["record"] == next(row for row in source if row["service"] == "Payments-API")
    requests = sum(row["requests"] for row in rows)
    errors = sum(row["errors"] for row in rows)
    cost = sum((Decimal(str(row["cost_usd"])) for row in rows if row["cost_usd"] >= 0), Decimal(0))
    assert (requests, errors, cost) == (44229319, 167518, Decimal("16713.25"))
    assert (summary["total_requests"], summary["total_errors"], summary["validated_total_cost"]) == (requests, errors, float(cost))
    assert summary["overall_error_rate"] == round(100 * errors / requests, 4)
    service_api = {item["service"]: item for item in client.get("/api/service-performance").json()["services"]}
    days = defaultdict(list)
    groups = defaultdict(list)
    for row in rows:
        days[row["date"]].append(row)
        groups[row["service"]].append(row)
    for name, group in groups.items():
        result = service_api[name]
        assert result["total_requests"] == sum(row["requests"] for row in group)
        assert result["total_errors"] == sum(row["errors"] for row in group)
        assert result["validated_total_cost"] == float(sum((Decimal(str(row["cost_usd"])) for row in group if row["cost_usd"] >= 0), Decimal(0)))
        assert result["latest_p95_ms"] == sorted((row for row in group if row["p95_ms"] is not None), key=lambda row: row["date"])[-1]["p95_ms"]
    daily = client.get("/api/trends").json()["daily"]
    assert [item["date"] for item in daily] == sorted(days)
    for item in daily:
        assert item["requests"] == sum(row["requests"] for row in days[item["date"]])
        assert item["errors"] == sum(row["errors"] for row in days[item["date"]])


@pytest.mark.parametrize("endpoint,key", [("health", "status"), ("services", "services"), ("usage", "records"), ("summary", "total_requests"), ("trends", "daily"), ("service-performance", "services"), ("insights", "insights"), ("data-quality", "source_records")])
def test_endpoints_respond(client, endpoint, key):
    response = client.get(f"/api/{endpoint}")
    assert response.status_code == 200
    assert key in response.json()


def test_filter_validation_and_empty_results(client):
    response = client.get("/api/usage", params={"service": "search", "start_date": "2026-10-20", "end_date": "2026-10-30"})
    assert response.status_code == 200
    assert len(response.json()["records"]) == 11
    assert all(row["service"] == "search" for row in response.json()["records"])
    assert client.get("/api/usage", params={"service": "unknown"}).status_code == 422
    assert client.get("/api/summary", params={"start_date": "2026-10-30", "end_date": "2026-10-01"}).status_code == 422
    assert client.get("/api/summary", params={"start_date": "2026-1-1"}).status_code == 422
    assert client.get("/api/usage", params={"search": "not-a-service"}).json()["records"] == []
    assert all("pay" in row["service"] for row in client.get("/api/usage", params={"search": "pay"}).json()["records"])


def test_known_anomalies_and_dynamic_insights(client):
    usage = client.get("/api/usage").json()["records"]
    assert len([row for row in usage if row["service"] == "payments-api" and row["date"] == "2026-10-12"]) == 1
    assert all(next(row for row in usage if row["service"] == service and row["date"] == day)["p95_ms"] is None for service, day in [("media-resize", "2026-10-05"), ("auth-api", "2026-10-15")])
    adjustment = next(row for row in usage if row["service"] == "search" and row["date"] == "2026-10-09")
    assert adjustment["cost_usd"] == -130.28 and not adjustment["cost_valid"]
    insights = client.get("/api/insights").json()["insights"]
    assert any(item["service"] == "search" and item["severity"] == "Critical" for item in insights)
