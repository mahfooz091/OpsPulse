import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { formatPercent } from "../utils/formatters";

export default function ErrorRateChart({ data }) {
  return <section className="panel chart-panel"><div className="section-heading"><div><p className="eyebrow">Reliability</p><h2>Daily error rate</h2></div><span className="chart-unit">%</span></div>
    {data.length ? <div className="chart-wrap"><ResponsiveContainer width="100%" height="100%"><LineChart data={data} margin={{ top: 6, right: 12, left: 0, bottom: 0 }}><CartesianGrid vertical={false} stroke="#e7edf5" /><XAxis dataKey="date" tickFormatter={(value) => value.slice(5)} tickLine={false} axisLine={false} minTickGap={24} /><YAxis tickFormatter={formatPercent} tickLine={false} axisLine={false} width={50} /><Tooltip formatter={(value) => [formatPercent(value), "Error rate"]} labelFormatter={(value) => `Date: ${value}`} /><Line type="monotone" dataKey="error_rate" stroke="#d14343" strokeWidth={2.5} dot={false} activeDot={{ r: 4 }} connectNulls={false} /></LineChart></ResponsiveContainer></div> : <p className="empty-inline">No error-rate data is available.</p>}
  </section>;
}
