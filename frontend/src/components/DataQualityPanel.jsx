import { ChevronDown, CircleHelp, ShieldCheck } from "lucide-react";
import { useState } from "react";

export default function DataQualityPanel({ quality, summary }) {
  const [open, setOpen] = useState(false);
  if (!quality) return null;
  const cards = [
    ["Source records", quality.source_records], ["Duplicates removed", quality.duplicates_removed], ["Missing latency", quality.missing_latency], ["Unverified cost", quality.unverified_cost_adjustments], ["Ambiguous service", quality.ambiguous_service_records], ["Missing service/days", quality.missing_service_date_combinations],
  ];
  if (quality.conflicting_records) cards.push(["Conflicting records", quality.conflicting_records]);
  if (quality.invalid_records) cards.push(["Invalid records", quality.invalid_records]);
  if (quality.invalid_cost || quality.missing_cost) cards.push(["Invalid / missing cost", quality.invalid_cost + quality.missing_cost]);
  return <section className="quality-panel" aria-labelledby="quality-heading"><button className="quality-toggle" type="button" onClick={() => setOpen(!open)} aria-expanded={open}>
    <span><ShieldCheck size={19} aria-hidden="true" /><span><b id="quality-heading">Data quality &amp; coverage</b><small>Source-wide counts; validated records preserve usable traffic data while isolating uncertain values.</small></span></span><ChevronDown size={19} className={open ? "chevron-up" : ""} aria-hidden="true" />
  </button>{open && <div className="quality-details"><p className="section-note">Current selection: {summary.record_count} validated records, {summary.data_quality_coverage.records_with_missing_latency} without latency, {summary.data_quality_coverage.excluded_cost_records} excluded cost values.</p><div className="quality-grid">{cards.map(([label, value]) => <div key={label}><span>{label}</span><strong>{value}</strong></div>)}</div><div className="quality-explanation"><CircleHelp size={17} aria-hidden="true" /><p>Exact duplicates are excluded. Missing p95 values remain as gaps. Negative cost values are preserved as possible credits but excluded from validated cost totals. <code>Payments-API</code> is not automatically mapped to another service; it is excluded until confirmed, which leaves its expected service/date combination visibly incomplete.</p></div></div>}
  </section>;
}
