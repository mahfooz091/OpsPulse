# OpsPulse — Service Operations Dashboard

OpsPulse turns thirty days of imperfect service-usage data into a practical morning operations view. It gives an operations lead three clear KPIs, service-level performance trends, deterministic investigation signals, and an explicit account of what the data cannot support.

## Features

- FastAPI backend that loads the supplied JSON file through a validation and cleaning pipeline.
- React/Vite dashboard with responsive filters for service, date range, and service-name search.
- Exactly three primary KPIs: total requests, total errors, and weighted overall error rate.
- Daily traffic and error-rate charts plus an intentionally service-specific p95 latency chart.
- Sortable, clickable service performance table with validated operating cost.
- Automated, deterministic insights for deteriorating errors or latency and transparent data-quality reporting.
- FastAPI Swagger documentation at `/docs`.

## Stack

- Frontend: React, Vite, Tailwind CSS, Recharts, Lucide icons.
- Backend: Python 3, FastAPI, Uvicorn, Pytest, and standard-library processing.
- Storage: the supplied `service-usage.json`; there is no database or external service.

## Run locally

Prerequisites: Node.js 20+ and Python 3.10+.

```bash
npm run setup
npm run dev
```

Then open [http://localhost:5173](http://localhost:5173). The API runs at `http://127.0.0.1:8000` and API documentation is at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

For a first-time shortcut, `npm start` performs setup and starts both services. The scripts use a project-local `.venv`; on Windows, the setup and backend launch scripts select the Windows virtual-environment path automatically.

## API

| Endpoint | Purpose |
| --- | --- |
| `GET /api/health` | Health check. |
| `GET /api/services` | Validated service names and source date boundaries. |
| `GET /api/usage` | Cleaned, sorted data records. |
| `GET /api/summary` | Dynamic KPI totals and data-coverage notes. |
| `GET /api/trends` | Chronological daily traffic, errors, rate, cost, and service p95 readings. |
| `GET /api/service-performance` | Per-service aggregates and seven-day comparisons. |
| `GET /api/insights` | Deterministic investigation signals. |
| `GET /api/data-quality` | Audit counts, issue records, and missing service/date combinations. |

`/api/usage`, `/api/summary`, `/api/trends`, `/api/service-performance`, and `/api/insights` support `service`, `start_date`, `end_date`, and `search`. Dates must be `YYYY-MM-DD`; an inverted date range is rejected with a 422 response.

## Metric definitions

- **Requests / errors:** sums of validated selected records.
- **Overall error rate:** `(total errors / total requests) × 100`, weighted by total traffic. It is never an average of daily or service percentages.
- **Latency:** supplied per-service daily p95 readings. A missing reading is shown as `N/A` and produces a chart gap. The UI never represents an arithmetic average as a combined global p95.
- **Validated cost:** sum of non-negative numeric cost entries. A negative entry remains in the audit record but is excluded as an unverified credit or adjustment.
- **Trend comparison:** current and previous seven calendar-day windows, anchored to the latest selected data date. Both periods need observations on all seven days; otherwise the service shows limited data and no deterioration insight. Error rates are weighted inside each period; average recorded daily p95 is clearly labelled as an average of measurements and requires at least four latency observations in each period.

## Data-quality decisions

The original JSON file is not changed. The backend reports every relevant decision:

- An exact duplicate is removed so it cannot inflate requests, errors, or cost.
- Missing or null latency is retained as null, excluded from latency calculations, and displayed as a gap rather than zero. A missing cost is also excluded from validated cost totals; both are flagged while valid traffic counts remain available.
- Negative cost remains visible as an unverified adjustment, but does not enter validated cost totals.
- `Payments-API` is not guessed to be `payments-api` or `web-gateway`. It is excluded from validated service aggregations pending confirmation and reported as an ambiguous identity.
- Data is sorted by date before API delivery. Expected service/date combinations are checked; the ambiguous record leaves its missing validated combination visible.
- Invalid core records (bad dates, missing fields, invalid request/error counts, or errors above requests) would be excluded with an audit issue. Invalid cost or latency only affects that field where possible.

## Operational insights

The built-in heuristic flags a service when its weighted error rate rises by at least 50% and 0.2 percentage points, its average recorded daily p95 rises by at least 50%, or its latest seven-day error rate reaches 1.5%. These thresholds are configurable code-level investigation signals, not SLA violations or root-cause claims. Data-quality concerns are surfaced separately as informational insight cards.

## Tests

Run backend tests after setup:

```bash
npm run test:backend
```

The test suite covers duplicate removal, missing field handling, strict dates, incomplete comparisons, insight detection, and weighted error-rate calculation. API smoke checks can confirm the health endpoint, Search date filtering, and data-quality report against the supplied dataset.

## Architecture decisions

FastAPI provides a compact typed HTTP boundary and automatic documentation. React/Vite supports a focused interactive dashboard with a Vite proxy to the local API. Analytics live on the backend so the dashboard and API use identical, auditable calculation rules. A JSON dataset is appropriate for this bounded historical take-home task, so no database, authentication, paid API, or infrastructure layer is introduced.

## Limitations and next improvements

This is historical analysis, not live monitoring. An ambiguous service identity and incomplete service/date coverage remain unresolved by design. Trend signals are heuristic, and daily p95 values cannot be merged into a true combined percentile.

With more time, I would add configurable service-specific SLA thresholds plus historical baseline alerting, and frontend integration tests for filters, empty states, and API failure recovery.

## AI-assisted development

Codex assisted with implementation, test construction, and local verification. The data-cleaning rules, API responses, build output, and actual test commands were reviewed against the supplied dataset during delivery.
