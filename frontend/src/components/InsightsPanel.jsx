import { useMemo } from "react";

function toInsights(niveau2, niveau4, niveau5) {
  const assignments = niveau2?.assignments || [];
  const overloaded = assignments.filter((item) => item.utilization_pct > 90).map((item) => item.truck_id);
  const underutilized = assignments.filter((item) => item.utilization_pct < 45).map((item) => item.truck_id);

  const inefficientZone = Object.entries(niveau2?.zone_loads_kg || {}).sort((a, b) => b[1] - a[1])[0]?.[0] || "N/A";

  const urgentNow = niveau5?.dynamic_timeline?.at(-1)?.urgent_points?.length || 0;
  const overflowPrediction = Math.min(100, urgentNow * 18 + 22);

  const fleetAdvice = overloaded.length > underutilized.length ? "Increase fleet by 1 truck" : "Current fleet size is sufficient";

  const routePerf = niveau4?.performance?.global_improvement_pct || 0;
  const co2 = niveau5?.objectives?.co2 || 0;
  const co2Opportunity = Math.max(0, co2 * 0.12);
  const baselineDistance = niveau4?.performance?.naive_distance_m || 0;
  const optimizedDistance = niveau4?.performance?.total_road_distance_m || 0;
  const improvementVsBaseline = baselineDistance > 0 ? ((baselineDistance - optimizedDistance) / baselineDistance) * 100 : 0;

  return {
    fleetAdvice,
    overloaded,
    underutilized,
    inefficientZone,
    overflowPrediction,
    routePerf,
    co2Opportunity,
    improvementVsBaseline
  };
}

export default function InsightsPanel({ niveau2, niveau4, niveau5 }) {
  const insights = useMemo(() => toInsights(niveau2, niveau4, niveau5), [niveau2, niveau4, niveau5]);

  return (
    <article className="panel insights">
      <h3>AI Insights</h3>
      <ul>
        <li>Fleet recommendation: {insights.fleetAdvice}</li>
        <li>Overloaded trucks: {insights.overloaded.join(", ") || "none"}</li>
        <li>Underutilized trucks: {insights.underutilized.join(", ") || "none"}</li>
        <li>Most inefficient zone: {insights.inefficientZone}</li>
        <li>Predicted overflow in next 4h: {insights.overflowPrediction}%</li>
        <li>Optimization effectiveness: {insights.routePerf.toFixed(1)}%</li>
        <li>CO2 reduction opportunity: {insights.co2Opportunity.toFixed(2)} kg/day</li>
        <li>Improvement vs baseline: {insights.improvementVsBaseline.toFixed(1)}%</li>
      </ul>
    </article>
  );
}
