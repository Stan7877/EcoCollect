export default function KpiCard({ title, value, unit }) {
  return (
    <article className="kpi-card">
      <p className="kpi-title">{title}</p>
      <h3 className="kpi-value">
        {value}
        <span>{unit}</span>
      </h3>
    </article>
  );
}
