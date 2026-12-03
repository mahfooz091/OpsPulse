import { AlertTriangle, CircleAlert, Info, SlidersHorizontal } from "lucide-react";
import { formatPercent } from "../utils/formatters";

const icons = { Critical: CircleAlert, Warning: AlertTriangle, Informational: Info };

export default function InsightsPanel({ insights, services, onSelectService }) {
  const noWarning = !insights.some((insight) => insight.severity !== "Informational");
  const insufficient = services.some((service) => service.performance_trend.status === "insufficient_data");
  return <section className="panel insights-panel" aria-labelledby="insights-heading">
    <div className="section-heading"><div><p className="eyebrow">Decision support</p><h2 id="insights-heading">Actionable insights</h2></div><span className="count-badge">{insights.length}</span></div>
    {noWarning && <p className="empty-inline">{insufficient ? "Insufficient data for a complete 14-day comparison for one or more services." : "No configured warning thresholds were triggered for this selection."}</p>}
    {insights.length > 0 && (
      <div className="insight-list">{insights.map((insight) => {
        const Icon = icons[insight.severity] || Info;
        const metric = insight.supporting_metrics?.current_period?.error_rate;
        return <article className={`insight insight-${insight.severity.toLowerCase()}`} key={`${insight.severity}-${insight.service || insight.title}`}>
          <Icon size={19} aria-hidden="true" /><div className="insight-main"><div className="insight-title-row"><h3>{insight.title}</h3><span className="severity">{insight.severity}</span></div><p>{insight.explanation}</p>
          {metric != null && <span className="supporting-metric">Current 7-day error rate: {formatPercent(metric)}</span>}
          <p className="suggestion"><b>Next:</b> {insight.suggested_investigation}</p></div>
          {insight.service && <button className="icon-button" type="button" title={`Filter by ${insight.service}`} aria-label={`Filter dashboard by ${insight.service}`} onClick={() => onSelectService(insight.service)}><SlidersHorizontal size={17} /></button>}
        </article>;
      })}</div>
    )}
  </section>;
}
