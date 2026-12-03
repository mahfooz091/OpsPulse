import { Activity, Database, RefreshCw } from "lucide-react";
import { formatDate } from "../utils/formatters";

export default function Header({ dateRange, quality, onRefresh, refreshing }) {
  const issues = (quality?.ambiguous_service_records || 0) + (quality?.unverified_cost_adjustments || 0) + (quality?.missing_service_date_combinations || 0);
  return (
    <header className="topbar">
      <div className="brand">
        <span className="brand-mark"><Activity aria-hidden="true" size={22} /></span>
        <div><h1>OpsPulse</h1><p>Service Operations Dashboard</p></div>
      </div>
      <div className="header-actions">
        <div className="dataset-range"><Database size={16} aria-hidden="true" /><span>{formatDate(dateRange?.start)} – {formatDate(dateRange?.end)}</span></div>
        <span className={`quality-chip ${issues ? "quality-attention" : "quality-clear"}`} aria-label={issues ? `${issues} data quality items to review` : "Data quality checks clear"}>
          <span aria-hidden="true">{issues ? "!" : "✓"}</span>{issues ? `${issues} quality items` : "Quality checked"}
        </span>
        <button className="button button-secondary refresh-button" type="button" onClick={onRefresh} disabled={refreshing}>
          <RefreshCw size={16} className={refreshing ? "spin" : ""} aria-hidden="true" /> Refresh
        </button>
      </div>
    </header>
  );
}
