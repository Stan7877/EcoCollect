import { useEffect, useMemo, useState } from "react";
import ActionButton from "../components/ActionButton";
import { useAppData } from "../context/AppDataContext";

function rankScenario(item) {
  const capacityScore = item.trucks * item.capacityMultiplier * 30;
  const ecoScore = item.weights.co2 * 100;
  const satisfactionScore = item.weights.satisfaction * 100;
  return (capacityScore + ecoScore + satisfactionScore - item.frequencyPerDay * 10).toFixed(1);
}

export default function ScenarioBuilderPage() {
  const { scenario, scenarios, actionLoading, saveScenario, loadScenario, applyScenario } = useAppData();
  const [draft, setDraft] = useState(scenario);

  useEffect(() => {
    setDraft(scenario);
  }, [scenario]);

  const ranked = useMemo(
    () =>
      scenarios
        .map((item) => ({ ...item, rankScore: rankScenario(item) }))
        .sort((a, b) => Number(b.rankScore) - Number(a.rankScore)),
    [scenarios]
  );

  function updateField(key, value) {
    setDraft((prev) => ({ ...prev, [key]: value }));
  }

  function updateWeight(key, value) {
    setDraft((prev) => ({ ...prev, weights: { ...prev.weights, [key]: value } }));
  }

  return (
    <div className="stack-gap">
      <section className="panel">
        <h3>Scenario Builder</h3>
        <div className="form-grid">
          <label>Name<input value={draft.name} onChange={(e) => updateField("name", e.target.value)} /></label>
          <label>Trucks<input type="number" min="1" value={draft.trucks} onChange={(e) => updateField("trucks", Number(e.target.value))} /></label>
          <label>Capacity Multiplier<input type="number" step="0.1" min="0.5" value={draft.capacityMultiplier} onChange={(e) => updateField("capacityMultiplier", Number(e.target.value))} /></label>
          <label>Service Frequency/day<input type="number" min="1" value={draft.frequencyPerDay} onChange={(e) => updateField("frequencyPerDay", Number(e.target.value))} /></label>
          <label>Weight Cost<input type="number" step="0.05" min="0" max="1" value={draft.weights.cost} onChange={(e) => updateWeight("cost", Number(e.target.value))} /></label>
          <label>Weight CO2<input type="number" step="0.05" min="0" max="1" value={draft.weights.co2} onChange={(e) => updateWeight("co2", Number(e.target.value))} /></label>
          <label>Weight Satisfaction<input type="number" step="0.05" min="0" max="1" value={draft.weights.satisfaction} onChange={(e) => updateWeight("satisfaction", Number(e.target.value))} /></label>
        </div>
        <div className="row-gap">
          <ActionButton onClick={() => saveScenario(draft)}>Save Scenario</ActionButton>
          <ActionButton loading={actionLoading} onClick={() => applyScenario(draft)}>Apply Scenario</ActionButton>
        </div>
      </section>

      <section className="panel">
        <h3>Scenario Ranking</h3>
        <table className="rank-table">
          <thead>
            <tr>
              <th>Scenario</th>
              <th>Trucks</th>
              <th>Capacity x</th>
              <th>Weights</th>
              <th>Score</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {ranked.map((item) => (
              <tr key={item.id}>
                <td>{item.name}</td>
                <td>{item.trucks}</td>
                <td>{item.capacityMultiplier.toFixed(2)}</td>
                <td>{item.weights.cost}/{item.weights.co2}/{item.weights.satisfaction}</td>
                <td>{item.rankScore}</td>
                <td><ActionButton loading={actionLoading} onClick={() => loadScenario(item.id)}>Load</ActionButton></td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
