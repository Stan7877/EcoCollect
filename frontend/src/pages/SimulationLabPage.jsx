import { useEffect, useMemo, useState } from "react";
import ActionButton from "../components/ActionButton";
import { useAppData } from "../context/AppDataContext";

const EVENTS = [
  { id: "traffic_spike", label: "Traffic spike", severity: "medium", detail: "City center congestion" },
  { id: "truck_breakdown", label: "Truck breakdown", severity: "high", detail: "Vehicle unavailable" },
  { id: "emergency_overflow", label: "Emergency overflow", severity: "critical", detail: "Container over 95%" }
];

export default function SimulationLabPage() {
  const {
    simulation,
    actionLoading,
    playbackSpeed,
    setPlaybackSpeed,
    startPlayback,
    pausePlayback,
    replayPlayback,
    tickSimulation,
    injectEvent,
    triggerReoptimization,
    niveau4,
    niveau5
  } = useAppData();

  const [timeSlider, setTimeSlider] = useState(0);
  const [replayCursor, setReplayCursor] = useState(0);
  const [autoRun, setAutoRun] = useState(false);

  useEffect(() => {
    if (!autoRun) {
      return undefined;
    }
    const interval = setInterval(() => {
      tickSimulation(30);
      setTimeSlider((prev) => Math.min(86400, prev + 30 * playbackSpeed));
    }, 400);
    return () => clearInterval(interval);
  }, [autoRun, playbackSpeed, tickSimulation]);

  const replayPoint = useMemo(() => {
    const history = simulation?.history || [];
    if (!history.length) {
      return null;
    }
    return history[Math.min(history.length - 1, replayCursor)] || null;
  }, [simulation, replayCursor]);

  async function handleStart() {
    await startPlayback();
    setAutoRun(true);
  }

  async function handlePause() {
    setAutoRun(false);
    await pausePlayback();
  }

  async function inject(item) {
    await injectEvent(item.id, item.severity, item.detail);
  }

  return (
    <div className="stack-gap">
      <section className="panel sim-toolbar">
        <div>
          <h3>Simulation Lab</h3>
          <p>Time control, event injection, replay, and live re-optimization.</p>
        </div>
        <div className="row-gap">
          <ActionButton loading={actionLoading} onClick={handleStart}>Run</ActionButton>
          <ActionButton loading={actionLoading} onClick={handlePause}>Pause</ActionButton>
          <ActionButton loading={actionLoading} onClick={() => triggerReoptimization()}>Trigger Re-optimization</ActionButton>
          <ActionButton onClick={replayPlayback}>Replay</ActionButton>
        </div>
      </section>

      <section className="panel">
        <label>Time Slider ({Math.round(timeSlider / 3600)}h)</label>
        <input
          type="range"
          min="0"
          max="86400"
          value={timeSlider}
          onChange={(e) => {
            const next = Number(e.target.value);
            setTimeSlider(next);
          }}
        />
        <div className="speed-group">
          {[1, 5, 20, 50].map((value) => (
            <ActionButton key={value} selected={value === playbackSpeed} onClick={() => setPlaybackSpeed(value)}>
              {value}x
            </ActionButton>
          ))}
        </div>
      </section>

      <section className="panel row-wrap">
        {EVENTS.map((item) => (
          <ActionButton loading={actionLoading} key={item.id} onClick={() => inject(item)}>{item.label}</ActionButton>
        ))}
      </section>

      <section className="panel">
        <h3>Replay Mode</h3>
        <input
          type="range"
          min="0"
          max={Math.max(0, (simulation?.history || []).length - 1)}
          value={replayCursor}
          onChange={(e) => setReplayCursor(Number(e.target.value))}
        />
        <p>Replay snapshot: {replayPoint ? `${replayPoint.t}s | events ${replayPoint.events}` : "No history yet"}</p>
      </section>

      <section className="panel">
        <h3>Live Event Feed</h3>
        <ul>
          {(simulation?.events || []).slice().reverse().map((evt, idx) => (
            <li key={`${evt.type}-${idx}`}>{evt.type} [{evt.severity}] at {evt.at_elapsed_seconds}s</li>
          ))}
        </ul>
      </section>

      <section className="panel">
        <h3>Live KPI Stream</h3>
        <div className="metric-rows">
          <div><span>Distance</span><strong>{((niveau4?.performance?.total_road_distance_m || 0) / 1000).toFixed(2)} km</strong></div>
          <div><span>CO2</span><strong>{(niveau5?.objectives?.co2 || 0).toFixed(2)} kg</strong></div>
          <div><span>Satisfaction</span><strong>{(niveau5?.objectives?.satisfaction || 0).toFixed(1)}%</strong></div>
          <div><span>Elapsed simulation</span><strong>{(simulation?.elapsed_seconds || 0).toFixed(0)} s</strong></div>
        </div>
      </section>
    </div>
  );
}
