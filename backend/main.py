"""FastAPI application for the OpsPulse dashboard."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .analytics import build_insights, build_service_performance, build_summary, build_trends
from .data_processing import EXPECTED_SERVICES, filter_records, load_dataset

app = FastAPI(title="OpsPulse API", version="1.0.0", description="Validated service operations analytics.")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)

FilterValue = Annotated[str | None, Query(description="Optional YYYY-MM-DD filter or validated service name.")]


@lru_cache(maxsize=1)
def dataset() -> dict:
    return load_dataset()


def selected_records(service: FilterValue = None, start_date: FilterValue = None, end_date: FilterValue = None, search: FilterValue = None) -> list[dict]:
    try:
        return filter_records(dataset()["records"], service, start_date, end_date, search)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/services")
def services() -> dict:
    quality = dataset()["quality"]
    return {"services": list(EXPECTED_SERVICES), "date_range": {"start": quality["coverage_start"], "end": quality["coverage_end"]}}


@app.get("/api/usage")
def usage(service: FilterValue = None, start_date: FilterValue = None, end_date: FilterValue = None, search: FilterValue = None) -> dict:
    records = selected_records(service, start_date, end_date, search)
    return {"records": records, "count": len(records)}


@app.get("/api/summary")
def summary(service: FilterValue = None, start_date: FilterValue = None, end_date: FilterValue = None, search: FilterValue = None) -> dict:
    return build_summary(selected_records(service, start_date, end_date, search), dataset()["quality"])


@app.get("/api/trends")
def trends(service: FilterValue = None, start_date: FilterValue = None, end_date: FilterValue = None, search: FilterValue = None) -> dict:
    return build_trends(selected_records(service, start_date, end_date, search))


@app.get("/api/service-performance")
def service_performance(service: FilterValue = None, start_date: FilterValue = None, end_date: FilterValue = None, search: FilterValue = None) -> dict:
    return {"services": build_service_performance(selected_records(service, start_date, end_date, search))}


@app.get("/api/insights")
def insights(service: FilterValue = None, start_date: FilterValue = None, end_date: FilterValue = None, search: FilterValue = None) -> dict:
    return {"insights": build_insights(selected_records(service, start_date, end_date, search), dataset()["quality"])}


@app.get("/api/data-quality")
def data_quality() -> dict:
    return dataset()["quality"]
