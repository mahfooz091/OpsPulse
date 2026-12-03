export default function KPICard({ icon: Icon, label, value, description, tone = "blue" }) {
  return <article className={`kpi-card kpi-${tone}`}>
    <div className="kpi-icon"><Icon size={20} aria-hidden="true" /></div>
    <div><p className="eyebrow">{label}</p><strong>{value}</strong><p className="kpi-description">{description}</p></div>
  </article>;
}
