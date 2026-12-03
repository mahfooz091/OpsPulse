import { RotateCcw, Search, SlidersHorizontal } from "lucide-react";

export default function FilterBar({ filters, services, dateRange, onChange, onReset }) {
  const start = filters.startDate || dateRange?.start || "";
  const end = filters.endDate || dateRange?.end || "";
  return (
    <section className="filter-bar" aria-label="Dashboard filters">
      <div className="filter-label"><SlidersHorizontal size={17} aria-hidden="true" /> Filters</div>
      <label>Service
        <select value={filters.service} onChange={(event) => onChange("service", event.target.value)}>
          <option value="">All services</option>
          {services.map((service) => <option key={service} value={service}>{service}</option>)}
        </select>
      </label>
      <label>Start date
        <input type="date" min={dateRange?.start} max={end || dateRange?.end} value={start} onChange={(event) => onChange("startDate", event.target.value)} />
      </label>
      <label>End date
        <input type="date" min={start || dateRange?.start} max={dateRange?.end} value={end} onChange={(event) => onChange("endDate", event.target.value)} />
      </label>
      <label className="search-field"><span className="sr-only">Search service names</span><Search size={17} aria-hidden="true" />
        <input type="search" value={filters.search} onChange={(event) => onChange("search", event.target.value)} placeholder="Search services" />
      </label>
      <button className="button button-text" type="button" onClick={onReset}><RotateCcw size={15} aria-hidden="true" /> Reset</button>
    </section>
  );
}
