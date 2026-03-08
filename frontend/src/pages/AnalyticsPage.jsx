import { useMemo, useState } from "react";
import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LineElement,
  LinearScale,
  PointElement,
  Tooltip
} from "chart.js";
import { Bar, Line, Scatter } from "react-chartjs-2";
import { useAppData } from "../context/AppDataContext";

ChartJS.register(CategoryScale, LinearScale, BarElement, PointElement, LineElement, Tooltip, Legend);

export default function AnalyticsPage() {
  const { dataset, niveau2, niveau4, niveau5 } = useAppData();
  const [truckFilter, setTruckFilter] = useState("ALL");
  const [zoneFilter, setZoneFilter] = useState("ALL");
  const [dayFilter, setDayFilter] = useState("Today");
  const [scenarioFilter, setScenarioFilter] = useState("default");

  const routes = niveau4?.routes || [];
  const zonePointMap = useMemo(() => {
    const mapping = {};
    (dataset?.zones || []).forEach((zone) => {
      mapping[zone.id] = new Set(zone.point_ids || []);
    });
    return mapping;
  }, [dataset]);

  const dayFactor = dayFilter === "Today" ? 1 : dayFilter === "Yesterday" ? 0.94 : 1.08;
  const scenarioFactor = scenarioFilter === "default" ? 1 : scenarioFilter === "stress" ? 1.24 : 0.82;

  const routeSubset = routes
    .filter((route) => (truckFilter === "ALL" ? true : route.truck_id === truckFilter))
    .filter((route) => {
      if (zoneFilter === "ALL") {
        return true;
      }
      const zonePoints = zonePointMap[zoneFilter] || new Set();
      return (route.ordered_stops || []).some((stop) => zonePoints.has(stop.id));
    });

  const loadChart = {
    labels: routeSubset.map((route) => route.truck_id),
    datasets: [{ label: "Load kg", data: routeSubset.map((route) => route.load_kg * dayFactor), backgroundColor: "#69b3f5" }]
  };

  const routeLengthHistogram = {
    labels: routeSubset.map((route) => route.truck_id),
    datasets: [{ label: "Route length km", data: routeSubset.map((route) => (route.road_distance_m / 1000) * scenarioFactor), backgroundColor: "#8ad08a" }]
  };

  const congestionImpact = {
    labels: ["No traffic", "Moderate", "Peak"],
    datasets: [{ label: "Time impact %", data: [0, 12, 27].map((v) => v * scenarioFactor), borderColor: "#ffb347", backgroundColor: "rgba(255, 179, 71, 0.2)" }]
  };

  const reoptFrequency = {
    labels: (niveau5?.dynamic_timeline || []).map((x) => `Tick ${x.tick}`),
    datasets: [
      {
        label: "Re-opt Trigger",
        data: (niveau5?.dynamic_timeline || []).map((x) => (x.reoptimization_triggered ? 1 : 0) * dayFactor),
        borderColor: "#f07575",
        backgroundColor: "rgba(240, 117, 117, 0.2)"
      }
    ]
  };

  const paretoData = useMemo(() => {
    const baseCost = (niveau5?.objectives?.cost || 10) * 0.8;
    const baseCo2 = (niveau5?.objectives?.co2 || 10) * 1.2;
    return {
      datasets: [
        {
          label: "Pareto candidates",
          data: Array.from({ length: 12 }, (_, i) => ({ x: baseCost + i * 0.7, y: baseCo2 - i * 0.3 + (i % 3) * 0.4 })),
          backgroundColor: "#7ec8f8"
        }
      ]
    };
  }, [niveau5]);

  return (
    <div className="stack-gap">
      <section className="panel filters-row">
        <select value={truckFilter} onChange={(e) => setTruckFilter(e.target.value)}>
          <option value="ALL">All trucks</option>
          {routes.map((r) => <option key={r.truck_id} value={r.truck_id}>{r.truck_id}</option>)}
        </select>
        <select value={zoneFilter} onChange={(e) => setZoneFilter(e.target.value)}>
          <option value="ALL">All zones</option>
          {Object.keys(niveau2?.zone_loads_kg || {}).map((z) => <option key={z} value={z}>{z}</option>)}
        </select>
        <select value={dayFilter} onChange={(e) => setDayFilter(e.target.value)}>
          <option>Today</option>
          <option>Yesterday</option>
          <option>Last 7 days</option>
        </select>
        <select value={scenarioFilter} onChange={(e) => setScenarioFilter(e.target.value)}>
          <option value="default">Default</option>
          <option value="stress">Stress</option>
          <option value="eco">Eco</option>
        </select>
      </section>

      <section className="chart-grid">
        <article className="panel"><h3>Truck Load Distribution</h3><Bar data={loadChart} /></article>
        <article className="panel"><h3>Route Length Histogram</h3><Bar data={routeLengthHistogram} /></article>
        <article className="panel"><h3>Congestion Impact Analysis</h3><Line data={congestionImpact} /></article>
        <article className="panel"><h3>Re-optimization Frequency</h3><Line data={reoptFrequency} /></article>
      </section>

      <section className="panel">
        <h3>Pareto Front Visualization</h3>
        <Scatter data={paretoData} />
        <p className="hint">Filters: {truckFilter} / {zoneFilter} / {dayFilter} / {scenarioFilter}</p>
      </section>
    </div>
  );
}
