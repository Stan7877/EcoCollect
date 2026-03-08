import { useMemo, useState } from "react";
import ActionButton from "../components/ActionButton";
import { useAppData } from "../context/AppDataContext";

function formatMetric(value, suffix = "") {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return "n/a";
  }
  return `${Number(value).toLocaleString(undefined, { maximumFractionDigits: 3 })}${suffix}`;
}

export default function StressPerformancePage() {
  const {
    actionLoading,
    dataset,
    meta,
    stressResult,
    allExperimentResults,
    niveau4,
    runStressTest,
    runPredefinedExperiment,
    runAllRequiredExperiments
  } = useAppData();
  const [numPoints, setNumPoints] = useState(120);
  const [numTrucks, setNumTrucks] = useState(12);

  const experiments = meta?.predefined_experiments || [];
  const vrpPerformance = stressResult?.vrp || niveau4?.performance || {};
  const perf = stressResult?.performance || {};
  const levelsMs = perf.levels_ms || {};
  const routing = stressResult?.routing || vrpPerformance?.routing_metrics || {};
  const perTruckRows = vrpPerformance?.per_truck_metrics || [];

  const latestExperimentLabel = stressResult?.experiment?.label || stressResult?.setup?.name || "Current";
  const aggregateFromBatch = useMemo(() => {
    const runs = allExperimentResults?.results || [];
    if (!runs.length) {
      return null;
    }
    return runs.map((run) => ({
      label: run?.experiment?.label || run?.setup?.name || "Run",
      points: run?.setup?.num_points || 0,
      trucks: run?.setup?.num_trucks || 0,
      distanceKm: (run?.vrp?.total_road_distance_km || 0),
      wasteKg: (run?.vrp?.total_waste_kg || 0),
      efficiency: (run?.vrp?.average_efficiency_ton_per_km || 0),
      execMs: (run?.performance?.total_ms || 0)
    }));
  }, [allExperimentResults]);

  return (
    <div className="stack-gap">
      <section className="panel">
        <h3>Required Submission Tests</h3>
        <p>Run professor scenarios: TEST 1 (5/50), TEST 2 (10/100), TEST 3 (20/500).</p>
      </section>

      <section className="panel">
        <h4>Predefined Experiments</h4>
        <div className="row-wrap">
          {experiments.map((item) => (
            <ActionButton key={item.id} loading={actionLoading} onClick={() => runPredefinedExperiment(item.id)}>
              {item.label} ({item.trucks} trucks / {item.points} points)
            </ActionButton>
          ))}
          <ActionButton loading={actionLoading} onClick={runAllRequiredExperiments}>Run All Required Tests</ActionButton>
        </div>
      </section>

      <section className="panel form-grid">
        <label>
          Custom points: {numPoints}
          <input type="range" min="20" max="500" step="10" value={numPoints} onChange={(e) => setNumPoints(Number(e.target.value))} />
        </label>

        <label>
          Custom trucks: {numTrucks}
          <input type="range" min="2" max="25" step="1" value={numTrucks} onChange={(e) => setNumTrucks(Number(e.target.value))} />
        </label>

        <div className="row-gap">
          <ActionButton loading={actionLoading} onClick={() => runStressTest(numPoints, numTrucks)}>Run Custom Generated Dataset</ActionButton>
        </div>
      </section>

      <section className="panel">
        <h4>Current Dataset</h4>
        <div className="metric-rows">
          <div><span>Scenario</span><strong>{dataset?.active_scenario || latestExperimentLabel}</strong></div>
          <div><span>Source</span><strong>{dataset?.dataset_source || "n/a"}</strong></div>
          <div><span>Points</span><strong>{dataset?.points?.length || 0}</strong></div>
          <div><span>Fleet size</span><strong>{dataset?.trucks?.length || 0}</strong></div>
        </div>
      </section>

      <section className="panel">
        <h4>Fleet Performance</h4>
        <div className="metric-rows">
          <div><span>Total distance</span><strong>{formatMetric(vrpPerformance?.total_road_distance_km, " km")}</strong></div>
          <div><span>Total waste</span><strong>{formatMetric(vrpPerformance?.total_waste_kg, " kg")}</strong></div>
          <div><span>Avg efficiency</span><strong>{formatMetric(vrpPerformance?.average_efficiency_ton_per_km, " ton/km")}</strong></div>
          <div><span>Algorithm runtime</span><strong>{formatMetric(vrpPerformance?.execution_time_ms, " ms")}</strong></div>
          <div><span>Pipeline runtime</span><strong>{formatMetric(perf?.total_ms, " ms")}</strong></div>
          <div><span>Routing success</span><strong>{formatMetric(vrpPerformance?.routing_success_rate_pct, "%")}</strong></div>
        </div>
      </section>

      <section className="panel">
        <h4>Per-Truck Efficiency</h4>
        <table className="rank-table">
          <thead>
            <tr>
              <th>Truck</th>
              <th>Distance (km)</th>
              <th>Waste (kg)</th>
              <th>Tonnage per km</th>
            </tr>
          </thead>
          <tbody>
            {perTruckRows.map((row) => (
              <tr key={row.truck_id}>
                <td>{row.truck_id}</td>
                <td>{formatMetric(row.distance_km)}</td>
                <td>{formatMetric(row.waste_collected_kg)}</td>
                <td>{formatMetric(row.tonnage_per_km)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      {aggregateFromBatch && (
        <section className="panel">
          <h4>Batch Results (Run All)</h4>
          <table className="rank-table">
            <thead>
              <tr>
                <th>Test</th>
                <th>Points</th>
                <th>Trucks</th>
                <th>Distance (km)</th>
                <th>Waste (kg)</th>
                <th>Avg eff. (ton/km)</th>
                <th>Runtime (ms)</th>
              </tr>
            </thead>
            <tbody>
              {aggregateFromBatch.map((item) => (
                <tr key={item.label}>
                  <td>{item.label}</td>
                  <td>{item.points}</td>
                  <td>{item.trucks}</td>
                  <td>{formatMetric(item.distanceKm)}</td>
                  <td>{formatMetric(item.wasteKg)}</td>
                  <td>{formatMetric(item.efficiency)}</td>
                  <td>{formatMetric(item.execMs)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="hint">Batch total runtime: {formatMetric(allExperimentResults?.summary?.total_runtime_ms, " ms")}</p>
        </section>
      )}

      <section className="chart-grid">
        <article className="panel">
          <h4>Level Computation Times</h4>
          <ul>
            {Object.entries(levelsMs).map(([level, value]) => (
              <li key={level}>{level}: {value} ms</li>
            ))}
          </ul>
        </article>

        <article className="panel">
          <h4>Routing API Metrics</h4>
          <ul>
            <li>Total route calls: {routing.calls || 0}</li>
            <li>Cache hits: {routing.cache_hits || 0}</li>
            <li>API calls: {routing.api_calls || 0}</li>
            <li>Avg latency: {routing.avg_latency_ms || 0} ms</li>
          </ul>
        </article>
      </section>
    </div>
  );
}
