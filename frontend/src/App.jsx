import { useState } from "react";
import { CircleAlert, Gauge, Layers3 } from "lucide-react";
import DataQualityPanel from "./components/DataQualityPanel";
import EmptyState from "./components/EmptyState";
import ErrorRateChart from "./components/ErrorRateChart";
import ErrorState from "./components/ErrorState";
import FilterBar from "./components/FilterBar";
import Header from "./components/Header";
import InsightsPanel from "./components/InsightsPanel";
import KPICard from "./components/KPICard";
import LatencyChart from "./components/LatencyChart";
import LoadingState from "./components/LoadingState";
import RequestsChart from "./components/RequestsChart";
import ServiceTable from "./components/ServiceTable";
import { useDashboardData } from "./hooks/useDashboardData";
import { formatCompact, formatNumber, formatPercent } from "./utils/formatters";

const defaultFilters = { service: "", startDate: "", endDate: "", search: "" };

export default function App() {
  const [filters, setFilters] = useState(defaultFilters);
  const [refreshKey, setRefreshKey] = useState(0);
  const { loading, error, data } = useDashboardData(filters, refreshKey);
  const updateFilter = (key, value) => setFilters((current) => ({ ...current, [key]: value }));
  const resetFilters = () => setFilters(defaultFilters);
  const selectService = (service) => setFilters((current) => ({ ...current, service, search: "" }));
  const retry = () => setRefreshKey((key) => key + 1);
  if (loading && !data) return <LoadingState />;
  if (error && !data) return <ErrorState message={error} onRetry={retry} />;
  const { services, summary, trends, performance, insights, quality } = data;
  const noResults = summary.record_count === 0;
  return <div className="app-shell"><Header dateRange={services.date_range} quality={quality} onRefresh={retry} refreshing={loading} />
    <main className="dashboard" aria-busy={loading}><FilterBar filters={filters} services={services.services} dateRange={services.date_range} onChange={updateFilter} onReset={resetFilters} />
    {loading && <p role="status" className="section-note">Updating dashboard for the selected filters…</p>}
    {error && <div className="refresh-error" role="alert">Could not refresh all data: {error}</div>}
    {noResults ? <EmptyState onReset={resetFilters} /> : <>
      <section className="kpi-grid" aria-label="Key performance indicators"><KPICard icon={Layers3} label="Total requests" value={formatCompact(summary.total_requests)} description={`${formatNumber(summary.total_requests)} validated requests in selection`} /><KPICard icon={CircleAlert} label="Total errors" value={formatNumber(summary.total_errors)} description="Summed from validated traffic records" tone="red" /><KPICard icon={Gauge} label="Overall error rate" value={formatPercent(summary.overall_error_rate)} description="Errors ÷ requests, weighted by traffic" tone="amber" /></section>
      <InsightsPanel insights={insights.insights} services={performance.services} onSelectService={selectService} />
      <section className="charts-grid"><RequestsChart data={trends.daily} /><ErrorRateChart data={trends.daily} /><LatencyChart data={trends.daily} service={filters.service} /></section>
      <ServiceTable services={performance.services} onSelectService={selectService} />
    </>}
    <DataQualityPanel quality={quality} summary={summary} />
    </main><footer>OpsPulse — Operational insights from service usage data. <span>Coverage: {services.date_range.start} to {services.date_range.end}</span></footer>
  </div>;
}
