import { lazy, Suspense, useMemo, useState } from "react";
import { useAppData } from "./context/AppDataContext";
import ToastStack from "./components/ToastStack";

const ExecutiveOverviewPage = lazy(() => import("./pages/ExecutiveOverviewPage"));
const AnalyticsPage = lazy(() => import("./pages/AnalyticsPage"));
const ControlCenterPage = lazy(() => import("./pages/ControlCenterPage"));
const SimulationLabPage = lazy(() => import("./pages/SimulationLabPage"));
const StressPerformancePage = lazy(() => import("./pages/StressPerformancePage"));
const ScenarioBuilderPage = lazy(() => import("./pages/ScenarioBuilderPage"));
const MapPage = lazy(() => import("./pages/MapPage"));

const TABS = [
  { id: "executive", label: "Executive" },
  { id: "analytics", label: "Analytics" },
  { id: "controls", label: "Control Center" },
  { id: "simulation", label: "Simulation Lab" },
  { id: "experiments", label: "Required Tests" },
  { id: "scenarios", label: "Scenarios" },
  { id: "map", label: "Smart Map" }
];

export default function App() {
  const [activeTab, setActiveTab] = useState("executive");
  const { darkMode, setDarkMode, simulation, lastActionMessage, actionLoading, notifications, dismissToast } = useAppData();

  const page = useMemo(() => {
    switch (activeTab) {
      case "analytics":
        return <AnalyticsPage />;
      case "simulation":
        return <SimulationLabPage />;
      case "controls":
        return <ControlCenterPage />;
      case "experiments":
        return <StressPerformancePage />;
      case "scenarios":
        return <ScenarioBuilderPage />;
      case "map":
        return <MapPage />;
      default:
        return <ExecutiveOverviewPage />;
    }
  }, [activeTab]);

  return (
    <div className={darkMode ? "app-shell dark" : "app-shell"}>
      <aside className="sidebar">
        <h1 className="brand">EcoCollect IQ</h1>
        {TABS.map((tab) => (
          <button
            key={tab.id}
            className={tab.id === activeTab ? "nav-item active" : "nav-item"}
            onClick={() => setActiveTab(tab.id)}
          >
            {tab.label}
          </button>
        ))}
      </aside>

      <main className="content">
        <header className="topbar">
          <h2>Logistics Intelligence Suite</h2>
          <div className="topbar-actions">
            <span className={simulation?.running ? "status-pill pulse" : "status-pill"}>
              {simulation?.running ? "Simulation Live" : "Standby"}
            </span>
            {lastActionMessage && <span className="status-message">{lastActionMessage}</span>}
            {actionLoading && <span className="status-message">Recalculating...</span>}
            <button onClick={() => setDarkMode((value) => !value)}>{darkMode ? "Light" : "Dark"}</button>
          </div>
        </header>
        <section className="page fade-in">
          <Suspense fallback={<div className="panel">Loading module...</div>}>{page}</Suspense>
        </section>
      </main>
      <ToastStack notifications={notifications} onDismiss={dismissToast} />
    </div>
  );
}
