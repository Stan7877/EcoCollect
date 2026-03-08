import { useEffect, useMemo, useState } from "react";
import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Title,
  Tooltip
} from "chart.js";
import { Bar, Line } from "react-chartjs-2";
import KpiCard from "../components/KpiCard";
import { fetchJson } from "../services/api";

ChartJS.register(CategoryScale, LinearScale, BarElement, PointElement, LineElement, Title, Tooltip, Legend);

export default function DashboardPage() {
  const [niveau4, setNiveau4] = useState(null);
  const [niveau5, setNiveau5] = useState(null);

  useEffect(() => {
    Promise.all([fetchJson("/api/niveau4"), fetchJson("/api/niveau5")])
      .then(([n4, n5]) => {
        setNiveau4(n4);
        setNiveau5(n5);
      })
      .catch(() => {
        setNiveau4(null);
        setNiveau5(null);
      });
  }, []);

  const kpis = useMemo(() => {
    const dist = niveau4?.performance?.total_road_distance_m || 0;
    const co2 = niveau5?.objectives?.co2 || 0;
    const satisfaction = niveau5?.objectives?.satisfaction || 0;
    const equity = niveau5?.objectives?.equity || 0;
    const utilization =
      niveau4?.routes?.length > 0
        ? niveau4.routes.reduce((acc, route) => acc + (route.load_kg / route.capacity_kg) * 100, 0) / niveau4.routes.length
        : 0;

    return [
      { title: "Distance", value: (dist / 1000).toFixed(2), unit: "km" },
      { title: "Cost", value: (dist * 0.0018).toFixed(2), unit: "USD" },
      { title: "CO2", value: co2.toFixed(2), unit: "kg" },
      { title: "Satisfaction", value: satisfaction.toFixed(1), unit: "%" },
      { title: "Utilization", value: utilization.toFixed(1), unit: "%" },
      { title: "Equity", value: equity.toFixed(1), unit: "%" }
    ];
  }, [niveau4, niveau5]);

  const loadChart = {
    labels: niveau4?.routes?.map((r) => r.truck_id) || [],
    datasets: [
      {
        label: "Truck Load (kg)",
        data: niveau4?.routes?.map((r) => r.load_kg) || [],
        backgroundColor: "#3086d6"
      }
    ]
  };

  const urgencyTimeline = {
    labels: niveau5?.dynamic_timeline?.map((entry) => `Tick ${entry.tick}`) || [],
    datasets: [
      {
        label: "Urgent Points",
        data: niveau5?.dynamic_timeline?.map((entry) => entry.urgent_points.length) || [],
        borderColor: "#e0892a",
        backgroundColor: "rgba(224, 137, 42, 0.2)"
      }
    ]
  };

  return (
    <div>
      <div className="kpi-grid">
        {kpis.map((kpi) => (
          <KpiCard key={kpi.title} title={kpi.title} value={kpi.value} unit={kpi.unit} />
        ))}
      </div>
      <div className="chart-grid">
        <article className="chart-card">
          <h3>Fleet Load Distribution</h3>
          <Bar data={loadChart} />
        </article>
        <article className="chart-card">
          <h3>Dynamic Urgency Timeline</h3>
          <Line data={urgencyTimeline} />
        </article>
      </div>
    </div>
  );
}
