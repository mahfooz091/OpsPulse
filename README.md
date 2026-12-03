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

Prerequisites: Node.js 20.19+, 22.13+, or 24+, and Python 3.10+.

```bash
git clone https://github.com/mahfooz091/OpsPulse.git
cd OpsPulse
npm start
```

Then open [http://localhost:5173](http://localhost:5173). The API runs at `http://127.0.0.1:8000` and API documentation is at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

`npm start` installs dependencies when needed, creates a project-local `.venv`, and starts both services. If port 5173 or 8000 is occupied, stop the application using that port and retry. `npm run setup` and `npm run dev` are also available separately. The scripts contain Windows paths, but Windows and Linux have not been tested in this audit. Backend changes require restarting the server.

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

The 241 source rows produce 239 validated rows: one exact duplicate and one ambiguous service identity are excluded. All traffic and cost aggregates use these validated rows; latency and cost are validated independently.

| Issue | Affected record | Decision and effect |
| --- | --- | --- |
| Exact duplicate | payments-api, 2026-10-12 | Remove the repeated row; its traffic, errors, and cost are counted once. |
| Missing latency | media-resize, 2026-10-05; auth-api, 2026-10-15 | Keep traffic and cost; exclude null latency from latency calculations and show gaps. |
| Negative cost | search, 2026-10-09, -$130.28 | Keep traffic and the original cost value, but exclude cost from validated totals; it may be a credit or an error. |
| Ambiguous identity | Payments-API, 2026-10-19 | Exclude the record pending confirmation; do not assign it to web-gateway or payments-api. All validated totals are affected. |
| Missing service/day | web-gateway, 2026-10-19 | Report the gap; do not invent a record. |

Conflicting rows for the same exact service and date are excluded pending review, rather than double-counted or arbitrarily selected. The data-quality panel reports source-wide counts even when filters are active.

- An exact duplicate is removed so it cannot inflate requests, errors, or cost.
- Missing or null latency is retained as null, excluded from latency calculations, and displayed as a gap rather than zero. A missing cost is also excluded from validated cost totals; both are flagged while valid traffic counts remain available.
- Negative cost remains visible as an unverified adjustment, but does not enter validated cost totals.
- `Payments-API` is not guessed to be `payments-api` or `web-gateway`. It is excluded from validated service aggregations pending confirmation and reported as an ambiguous identity.
- Data is sorted by date before API delivery. Expected service/date combinations are checked; the ambiguous record leaves its missing validated combination visible.
- Invalid core records (bad dates, missing service or traffic fields, invalid request/error counts, or errors above requests) are excluded with an audit issue. Missing or invalid region, cost, or latency affects that field while valid traffic is retained.

## Operational insights

The built-in heuristic flags a service when its weighted error rate rises by at least 50% and 0.2 percentage points, its average recorded daily p95 rises by at least 50%, or its latest seven-day error rate reaches 1.5%. These thresholds are configurable code-level investigation signals, not SLA violations or root-cause claims. Data-quality concerns are surfaced separately as informational insight cards.

## Tests

Run backend tests after setup:

```bash
npm run test:backend
npm run lint --prefix frontend
npm run build --prefix frontend
```

On 3 December 2026, 45 backend tests and API integration tests passed, frontend lint passed, and the production build succeeded. Independent reconciliation compared totals, daily traffic, and service aggregates with the source JSON. A clean macOS copy installed dependencies and served both applications with temporary alternate ports because the defaults were occupied. Browser checks covered filters, reset, insights, quality, empty state, retry, and widths from 320 to 1440 pixels. Automated frontend integration tests, Linux/Windows startup, and a clean-copy startup on the default ports were not verified. The Starlette test client emits an upstream AnyIO deprecation warning; Recharts 2 emits an install-time deprecation notice.

## Architecture decisions

FastAPI provides a compact typed HTTP boundary and automatic documentation. React/Vite supports a focused interactive dashboard with a Vite proxy to the local API. Analytics live on the backend so the dashboard and API use identical, auditable calculation rules. A JSON dataset is appropriate for this bounded historical take-home task, so no database, authentication, paid API, or infrastructure layer is introduced.

## Limitations and next improvements

This is historical analysis, not live monitoring. An ambiguous service identity and incomplete service/date coverage remain unresolved by design. Trend signals are heuristic, and daily p95 values cannot be merged into a true combined percentile.

With more time, I would add configurable service-specific SLA thresholds plus historical baseline alerting, and frontend integration tests for filters, empty states, and API failure recovery.

## AI-assisted development

Codex assisted with implementation, test construction, and local verification. The data-cleaning rules, API responses, build output, and actual test commands were reviewed against the supplied dataset during delivery.
