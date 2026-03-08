import { useEffect, useMemo, useState } from "react";
import ActionButton from "../components/ActionButton";
import { useAppData } from "../context/AppDataContext";

export default function ControlCenterPage() {
  const {
    dataset,
    meta,
    actionLoading,
    playbackSpeed,
    setPlaybackSpeed,
    addTruck,
    removeTruck,
    updateTruckCapacity,
    updateFleetSize,
    setOptimizationStrategy,
    setObjectiveWeights,
    selectCity,
    niveau4
  } = useAppData();

  const trucks = dataset?.trucks || [];
  const strategy = dataset?.optimization_strategy || "optimized";
  const objectiveWeights = dataset?.objective_weights || { cost: 0.35, co2: 0.25, satisfaction: 0.4 };

  const [fleetSizeDraft, setFleetSizeDraft] = useState(trucks.length || 1);
  const [weightsDraft, setWeightsDraft] = useState(objectiveWeights);
  const [weightsDirty, setWeightsDirty] = useState(false);

  useEffect(() => {
    setFleetSizeDraft(Math.max(1, trucks.length || 1));
  }, [trucks.length]);

  useEffect(() => {
    setWeightsDraft(objectiveWeights);
    setWeightsDirty(false);
  }, [objectiveWeights.cost, objectiveWeights.co2, objectiveWeights.satisfaction]);

  useEffect(() => {
    if (!weightsDirty) {
      return undefined;
    }
    const timeoutId = setTimeout(() => {
      setObjectiveWeights(weightsDraft);
      setWeightsDirty(false);
    }, 450);
    return () => clearTimeout(timeoutId);
  }, [weightsDraft, weightsDirty, setObjectiveWeights]);

  const utilizationByTruck = useMemo(() => {
    const mapping = {};
    (niveau4?.routes || []).forEach((route) => {
      const util = route.capacity_kg > 0 ? (route.load_kg / route.capacity_kg) * 100 : 0;
      mapping[route.truck_id] = util;
    });
    return mapping;
  }, [niveau4]);

  const selectedCity = dataset?.city?.replace(" (Stress)", "") || "Casablanca";

  async function removeLastTruck() {
    const latest = trucks[trucks.length - 1];
    if (latest) {
      await removeTruck(latest.id);
    }
  }

  function updateWeight(key, value) {
    const next = { ...weightsDraft, [key]: Number(value) };
    setWeightsDraft(next);
    setWeightsDirty(true);
  }

  return (
    <div className="stack-gap">
      <section className="panel">
        <h3>Interactive Control Panel</h3>
        <p>All changes trigger backend recalculation and live state synchronization.</p>
      </section>

      <section className="panel form-grid">
        <label>
          City Selector
          <select value={selectedCity} onChange={(e) => selectCity(e.target.value)}>
            {(meta?.available_cities || ["Casablanca"]).map((city) => (
              <option key={city} value={city}>{city}</option>
            ))}
          </select>
        </label>

        <label>
          Optimization Strategy
          <select value={strategy} onChange={(e) => setOptimizationStrategy(e.target.value)}>
            {(meta?.available_strategies || ["optimized", "balanced", "naive"]).map((item) => (
              <option key={item} value={item}>{item}</option>
            ))}
          </select>
        </label>

        <label>
          Simulation Speed ({playbackSpeed}x)
          <input type="range" min="1" max="50" value={playbackSpeed} onChange={(e) => setPlaybackSpeed(Number(e.target.value))} />
        </label>
      </section>

      <section className="panel">
        <h4>Objective Weights (auto-applied)</h4>
        <div className="form-grid">
          <label>
            Cost: {weightsDraft.cost.toFixed(2)}
            <input type="range" min="0" max="1" step="0.05" value={weightsDraft.cost} onChange={(e) => updateWeight("cost", e.target.value)} />
          </label>
          <label>
            CO2: {weightsDraft.co2.toFixed(2)}
            <input type="range" min="0" max="1" step="0.05" value={weightsDraft.co2} onChange={(e) => updateWeight("co2", e.target.value)} />
          </label>
          <label>
            Satisfaction: {weightsDraft.satisfaction.toFixed(2)}
            <input type="range" min="0" max="1" step="0.05" value={weightsDraft.satisfaction} onChange={(e) => updateWeight("satisfaction", e.target.value)} />
          </label>
        </div>
      </section>

      <section className="panel">
        <h4>Dynamic Fleet Management</h4>
        <div className="row-wrap">
          <ActionButton loading={actionLoading} onClick={() => addTruck({ capacityKg: 2800, speedMps: 8.0 })}>Add Truck</ActionButton>
          <ActionButton loading={actionLoading} onClick={removeLastTruck} disabled={trucks.length <= 1}>Remove Truck</ActionButton>
          <input type="number" min="1" value={fleetSizeDraft} onChange={(e) => setFleetSizeDraft(Number(e.target.value))} />
          <ActionButton loading={actionLoading} onClick={() => updateFleetSize(fleetSizeDraft)}>Apply Fleet Size</ActionButton>
        </div>

        <div className="stack-gap">
          {trucks.map((truck) => (
            <div key={truck.id} className="fleet-row">
              <span>{truck.id}</span>
              <input
                type="number"
                min="1000"
                defaultValue={Math.round(truck.capacity_kg)}
                onBlur={(e) => updateTruckCapacity(truck.id, Number(e.target.value))}
              />
              <span>{(utilizationByTruck[truck.id] || 0).toFixed(1)}% util</span>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
