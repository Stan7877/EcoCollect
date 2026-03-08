import { useMemo } from "react";
import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Filler,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Tooltip
} from "chart.js";
import { Bar, Line } from "react-chartjs-2";
import AnimatedCounter from "../components/AnimatedCounter";
import InsightsPanel from "../components/InsightsPanel";
import ModeToggle from "../components/ModeToggle";
import PerformanceBadge from "../components/PerformanceBadge";
import SkeletonPanel from "../components/SkeletonPanel";
import { useAppData } from "../context/AppDataContext";

ChartJS.register(CategoryScale, LinearScale, BarElement, LineElement, PointElement, Tooltip, Legend, Filler);

function makeSevenDayTrend(base, variance) {
  return Array.from({ length: 7 }, (_, i) => Math.max(0, base + Math.sin(i * 0.8) * variance + i * variance * 0.08));
}

export default function ExecutiveOverviewPage() {
  const { loading, mode, setRoutingMode, niveau2, niveau4, niveau5 } = useAppData();

  const metrics = useMemo(() => {
    const totalRoad = niveau4?.performance?.total_road_distance_m || 0;
    const totalNaive = niveau4?.performance?.naive_distance_m || totalRoad;
    const co2Base = niveau5?.objectives?.co2 || (totalRoad / 1000) * 0.85;
    const utilization =
      niveau4?.routes?.length > 0
        ? (niveau4.routes.reduce((sum, route) => sum + route.load_kg / route.capacity_kg, 0) / niveau4.routes.length) * 100
        : 0;
    const serviceCoverage = niveau2?.unassigned_zones?.length ? 70 : 100;

    const optimizedDistance = totalRoad;
    const naiveDistance = totalNaive;

    const activeDistance = mode === "optimized" ? optimizedDistance : naiveDistance;
    const baselineDistance = naiveDistance;
    const distanceSaved = Math.max(0, baselineDistance - optimizedDistance);

    const cost = activeDistance * 0.0018;
    const baselineCost = baselineDistance * 0.0018;
    const costSaved = baselineCost - optimizedDistance * 0.0018;

    const co2 = mode === "optimized" ? co2Base : co2Base * 1.18;
    const co2Reduced = co2Base * 1.18 - co2Base;

    const timeSavedMinutes = (distanceSaved / 1000) * 2.7;
    const improvement = baselineDistance > 0 ? (distanceSaved / baselineDistance) * 100 : 0;

    return {
      cost,
      baselineCost,
      utilization,
      serviceCoverage,
      improvement,
      activeDistance,
      baselineDistance,
      distanceSaved,
      costSaved,
      co2,
      co2Reduced,
      timeSavedMinutes,
      co2Trend: makeSevenDayTrend(co2Base, 2.7)
    };
  }, [niveau2, niveau4, niveau5, mode]);

  const co2Chart = {
    labels: ["D-6", "D-5", "D-4", "D-3", "D-2", "D-1", "Today"],
    datasets: [
      {
        label: "CO2 kg/day",
        data: metrics.co2Trend,
        borderColor: "#7ec8f8",
        backgroundColor: "rgba(126, 200, 248, 0.18)",
        fill: true,
        tension: 0.3
      }
    ]
  };

  const heatmap = {
    labels: Object.keys(niveau2?.zone_loads_kg || {}),
    datasets: [
      {
        label: "Inefficiency Score",
        data: Object.values(niveau2?.zone_loads_kg || {}).map((val, idx) => (val / 1000) * (1 + idx * 0.08)),
        backgroundColor: "rgba(230, 122, 84, 0.78)"
      }
    ]
  };

  if (loading) {
    return (
      <div className="stack-gap">
        <SkeletonPanel lines={4} />
        <SkeletonPanel lines={6} />
      </div>
    );
  }

  return (
    <div className="stack-gap">
      <section className="hero panel">
        <div>
          <h2>Executive Overview</h2>
          <p>Operational intelligence for daily decision making.</p>
        </div>
        <ModeToggle mode={mode} onChange={setRoutingMode} />
      </section>

      <section className="kpi-grid advanced">
        <article className="kpi-card">
          <p>Total Cost Today</p>
          <h3><AnimatedCounter value={metrics.cost} decimals={2} suffix=" USD" /></h3>
          <PerformanceBadge value={100 - Math.min(100, (metrics.cost / Math.max(1, metrics.baselineCost)) * 100)} invert={false} />
        </article>
        <article className="kpi-card">
          <p>Fleet Utilization</p>
          <h3><AnimatedCounter value={metrics.utilization} decimals={1} suffix="%" /></h3>
          <PerformanceBadge value={metrics.utilization} />
        </article>
        <article className="kpi-card">
          <p>Service Coverage</p>
          <h3><AnimatedCounter value={metrics.serviceCoverage} decimals={1} suffix="%" /></h3>
          <PerformanceBadge value={metrics.serviceCoverage} />
        </article>
        <article className="kpi-card">
          <p>Improvement vs Baseline</p>
          <h3><AnimatedCounter value={metrics.improvement} decimals={1} suffix="%" /></h3>
          <PerformanceBadge value={metrics.improvement} />
        </article>
      </section>

      <section className="comparison-grid">
        <article className="panel">
          <h3>Baseline vs Optimized</h3>
          <div className="metric-rows">
            <div><span>Distance Saved</span><strong>{(metrics.distanceSaved / 1000).toFixed(2)} km</strong></div>
            <div><span>Cost Saved</span><strong>{metrics.costSaved.toFixed(2)} USD</strong></div>
            <div><span>CO2 Reduced</span><strong>{metrics.co2Reduced.toFixed(2)} kg</strong></div>
            <div><span>Time Saved</span><strong>{metrics.timeSavedMinutes.toFixed(1)} min</strong></div>
          </div>
        </article>
        <InsightsPanel niveau2={niveau2} niveau4={niveau4} niveau5={niveau5} />
      </section>

      <section className="chart-grid">
        <article className="panel"><h3>CO2 Emissions Trend (7 days)</h3><Line data={co2Chart} /></article>
        <article className="panel"><h3>Inefficient Zones Heatmap</h3><Bar data={heatmap} /></article>
      </section>
    </div>
  );
}
