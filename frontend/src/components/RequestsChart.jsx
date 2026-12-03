import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { formatCompact, formatNumber } from "../utils/formatters";

export default function RequestsChart({ data }) {
  return <section className="panel chart-panel"><div className="section-heading"><div><p className="eyebrow">Traffic</p><h2>Daily request volume</h2></div><span className="chart-unit">Requests</span></div>
    {data.length ? <div className="chart-wrap"><ResponsiveContainer width="100%" height="100%"><BarChart data={data} margin={{ top: 6, right: 10, left: 0, bottom: 0 }}><CartesianGrid vertical={false} stroke="#e7edf5" /><XAxis dataKey="date" tickFormatter={(value) => value.slice(5)} tickLine={false} axisLine={false} minTickGap={24} /><YAxis tickFormatter={formatCompact} tickLine={false} axisLine={false} width={48} /><Tooltip formatter={(value) => [formatNumber(value), "Requests"]} labelFormatter={(value) => `Date: ${value}`} cursor={{ fill: "#f4f8fc" }} /><Bar dataKey="requests" fill="#246bce" radius={[3, 3, 0, 0]} /></BarChart></ResponsiveContainer></div> : <p className="empty-inline">No request records match the selected filters.</p>}
  </section>;
}
