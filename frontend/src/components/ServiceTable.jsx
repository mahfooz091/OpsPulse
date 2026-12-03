import { ArrowDown, ArrowUp, ArrowUpDown, TrendingDown, TrendingUp } from "lucide-react";
import { useMemo, useState } from "react";
import { formatCompact, formatCurrency, formatNumber, formatPercent } from "../utils/formatters";

const columns = [
  ["service", "Service"], ["total_requests", "Requests"], ["total_errors", "Errors"], ["error_rate", "Error rate"], ["latest_p95_ms", "Latest p95"], ["validated_total_cost", "Validated cost"],
];

export default function ServiceTable({ services, onSelectService }) {
  const [sort, setSort] = useState({ key: "error_rate", direction: "desc" });
  const sorted = useMemo(() => [...services].sort((a, b) => {
    const first = a[sort.key] ?? -Infinity; const second = b[sort.key] ?? -Infinity;
    const compare = typeof first === "string" ? first.localeCompare(second) : first - second;
    return sort.direction === "asc" ? compare : -compare;
  }), [services, sort]);
  const changeSort = (key) => setSort((current) => ({ key, direction: current.key === key && current.direction === "desc" ? "asc" : "desc" }));
  const sortIcon = (key) => sort.key !== key ? <ArrowUpDown size={14} aria-hidden="true" /> : sort.direction === "asc" ? <ArrowUp size={14} aria-hidden="true" /> : <ArrowDown size={14} aria-hidden="true" />;
  return <section className="panel table-panel" aria-labelledby="performance-heading"><div className="section-heading table-heading"><div><p className="eyebrow">Service portfolio</p><h2 id="performance-heading">Service performance</h2><p className="section-note">Validated cost excludes unverified credits or invalid values.</p></div><span className="total-cost">{formatCurrency(services.reduce((sum, item) => sum + item.validated_total_cost, 0))}<small>validated cost</small></span></div>
    <div className="table-scroll"><table><thead><tr>{columns.map(([key, label]) => <th key={key} scope="col"><button onClick={() => changeSort(key)} type="button">{label}{sortIcon(key)}</button></th>)}<th scope="col">Attention</th></tr></thead>
    <tbody>{sorted.map((service) => { const deteriorating = service.performance_trend.status === "deteriorating"; return <tr key={service.service} tabIndex="0" role="button" onClick={() => onSelectService(service.service)} onKeyDown={(event) => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); onSelectService(service.service); } }}>
      <td><strong>{service.service}</strong><small>{service.region ?? "N/A"}</small></td><td>{formatCompact(service.total_requests)}<small>{formatNumber(service.total_requests)} total</small></td><td>{formatNumber(service.total_errors)}</td><td className={deteriorating ? "value-warning" : ""}>{formatPercent(service.error_rate)}</td><td>{service.latest_p95_ms == null ? "N/A" : `${formatNumber(service.latest_p95_ms)} ms`}{service.latest_p95_date && <small>{service.latest_p95_date}</small>}</td><td>{formatCurrency(service.validated_total_cost)}</td><td><span className={`trend trend-${service.performance_trend.status}`}>{deteriorating ? <TrendingUp size={15} /> : <TrendingDown size={15} />}{service.performance_trend.status === "deteriorating" ? "Review" : service.performance_trend.status === "stable" ? "Stable" : "Limited data"}</span></td>
    </tr>; })}</tbody></table></div>
    {!services.length && <p className="empty-inline">No service performance rows match the selected filters.</p>}
  </section>;
}
