import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { formatNumber } from "../utils/formatters";

export default function LatencyChart({ data, service }) {
  if (!service) return <section className="panel chart-panel latency-placeholder"><div className="section-heading"><div><p className="eyebrow">Latency</p><h2>Daily p95 latency</h2></div><span className="chart-unit">Milliseconds</span></div><p>Select a service to view its daily p95 latency. Service p95 readings are not combined into a misleading global percentile.</p></section>;
  const chartData = data.map((point) => ({ date: point.date, p95: point.p95_by_service?.[service] ?? null }));
  return <section className="panel chart-panel"><div className="section-heading"><div><p className="eyebrow">Latency · {service}</p><h2>Daily p95 latency</h2></div><span className="chart-unit">ms</span></div>
    <div className="chart-wrap"><ResponsiveContainer width="100%" height="100%"><LineChart data={chartData} margin={{ top: 6, right: 12, left: 0, bottom: 0 }}><CartesianGrid vertical={false} stroke="#e7edf5" /><XAxis dataKey="date" tickFormatter={(value) => value.slice(5)} tickLine={false} axisLine={false} minTickGap={24} /><YAxis tickFormatter={(value) => `${value}ms`} tickLine={false} axisLine={false} width={50} /><Tooltip formatter={(value) => [value == null ? "N/A" : `${formatNumber(value)} ms`, "Daily p95"]} labelFormatter={(value) => `Date: ${value}`} /><Line type="monotone" dataKey="p95" stroke="#8b5bc7" strokeWidth={2.5} dot={false} activeDot={{ r: 4 }} connectNulls={false} /></LineChart></ResponsiveContainer></div>
  </section>;
}
