import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { fetchJson, postJson } from "../services/api";
import { createTruckAnimator } from "../services/simulationEngine";

const AppDataContext = createContext(null);
const TOAST_TIMEOUT_MS = 3200;

const DEFAULT_SCENARIO = {
  id: "default",
  name: "Base Scenario",
  trucks: 2,
  capacityMultiplier: 1,
  frequencyPerDay: 1,
  weights: { cost: 0.35, co2: 0.25, satisfaction: 0.4 }
};

function normalizeRoutes(level4, mode) {
  const routes = level4?.routes || [];
  if (mode === "naive") {
    return routes.map((route) => ({
      ...route,
      geometry: route.naive_geometry || { type: "LineString", coordinates: [] }
    }));
  }
  return routes.map((route) => ({
    ...route,
    geometry: route.optimized_geometry || { type: "LineString", coordinates: [] }
  }));
}

export function AppDataProvider({ children }) {
  const [mode, setMode] = useState("optimized");
  const [darkMode, setDarkMode] = useState(true);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [lastActionMessage, setLastActionMessage] = useState("");
  const [notifications, setNotifications] = useState([]);

  const [dataset, setDataset] = useState(null);
  const [meta, setMeta] = useState({ available_cities: [], available_strategies: [], predefined_experiments: [] });
  const [stressResult, setStressResult] = useState(null);
  const [allExperimentResults, setAllExperimentResults] = useState(null);
  const [levels, setLevels] = useState({
    niveau1: null,
    niveau2: null,
    niveau3: null,
    niveau4: null,
    niveau5: null
  });
  const [simulation, setSimulation] = useState(null);

  const [playbackSpeed, setPlaybackSpeed] = useState(5);
  const [liveTruckPositions, setLiveTruckPositions] = useState({});
  const [liveRouteProgress, setLiveRouteProgress] = useState({});

  const animatorsRef = useRef({});
  const toastCounterRef = useRef(1);
  const routingFailureSignatureRef = useRef("");

  const [scenario, setScenario] = useState(DEFAULT_SCENARIO);
  const [scenarios, setScenarios] = useState(() => {
    const raw = localStorage.getItem("ecocollect.scenarios");
    return raw ? JSON.parse(raw) : [DEFAULT_SCENARIO];
  });

  useEffect(() => {
    localStorage.setItem("ecocollect.scenarios", JSON.stringify(scenarios));
  }, [scenarios]);

  const routesForMap = useMemo(() => normalizeRoutes(levels.niveau4, mode), [levels.niveau4, mode]);

  const dismissToast = useCallback((id) => {
    setNotifications((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const pushToast = useCallback(
    (type, message) => {
      const id = toastCounterRef.current;
      toastCounterRef.current += 1;
      setNotifications((prev) => [...prev, { id, type, message }]);
      window.setTimeout(() => dismissToast(id), TOAST_TIMEOUT_MS);
    },
    [dismissToast]
  );

  const applySnapshot = useCallback((snapshot) => {
    if (!snapshot) {
      return;
    }
    const nextLevels = snapshot.levels || {};
    setMeta(snapshot.meta || { available_cities: [], available_strategies: [], predefined_experiments: [] });
    setDataset(snapshot.dataset || null);
    const strategy = snapshot.dataset?.optimization_strategy;
    setMode(strategy === "naive" ? "naive" : "optimized");
    setLevels({
      niveau1: nextLevels.niveau1 || null,
      niveau2: nextLevels.niveau2 || null,
      niveau3: nextLevels.niveau3 || null,
      niveau4: nextLevels.niveau4 || null,
      niveau5: nextLevels.niveau5 || null
    });
    setSimulation(snapshot.simulation || null);

    const perf = nextLevels?.niveau4?.performance || {};
    const failedRoutes = Number(perf.failed_routes || 0);
    const signature = `${failedRoutes}:${Number(perf.successful_routes || 0)}`;
    if (failedRoutes > 0 && routingFailureSignatureRef.current !== signature) {
      routingFailureSignatureRef.current = signature;
      pushToast("error", `OSRM routing failed for ${failedRoutes} truck route(s). Routes are hidden until road geometry is available.`);
    } else if (failedRoutes === 0) {
      routingFailureSignatureRef.current = "";
    }
  }, [pushToast]);

  const refreshData = useCallback(async () => {
    setLoading(true);
    try {
      const payload = await fetchJson("/api/snapshot");
      applySnapshot(payload.snapshot);
    } catch (error) {
      pushToast("error", `Snapshot refresh failed: ${error.message}`);
    } finally {
      setLoading(false);
    }
  }, [applySnapshot, pushToast]);

  const initializeAnimators = useCallback(
    (routesInput) => {
      Object.values(animatorsRef.current).forEach((animator) => animator.pause());
      animatorsRef.current = {};

      const nextPositions = {};
      const nextProgress = {};

      routesInput.forEach((route) => {
        const coordinates = route.geometry?.coordinates || [];
        if (!coordinates.length) {
          return;
        }
        const animator = createTruckAnimator(coordinates, 8.2);
        animator.setSpeed(playbackSpeed);
        animatorsRef.current[route.truck_id] = animator;
        nextPositions[route.truck_id] = animator.getPosition();
        nextProgress[route.truck_id] = 1;
      });

      if (Object.keys(nextPositions).length) {
        const merged = { ...nextPositions };
        const fallback = simulation?.truck_positions || {};
        Object.keys(fallback).forEach((truckId) => {
          if (!merged[truckId]) {
            merged[truckId] = fallback[truckId];
          }
        });
        const depot = dataset?.depot;
        if (depot && dataset?.trucks) {
          dataset.trucks.forEach((truck) => {
            if (!merged[truck.id]) {
              merged[truck.id] = { lat: depot.lat, lng: depot.lng };
            }
          });
        }
        setLiveTruckPositions(merged);
        setLiveRouteProgress(nextProgress);
      } else if (simulation?.truck_positions) {
        setLiveTruckPositions(simulation.truck_positions);
        setLiveRouteProgress({});
      } else {
        setLiveTruckPositions({});
        setLiveRouteProgress({});
      }
    },
    [dataset, playbackSpeed, simulation]
  );

  useEffect(() => {
    refreshData();
  }, [refreshData]);

  useEffect(() => {
    const intervalMs = simulation?.running ? 1000 : 5000;
    const polling = setInterval(() => {
      fetchJson("/api/simulation/status")
        .then((payload) => {
          const next = payload.simulation || payload;
          setSimulation(next);
        })
        .catch(() => {});
    }, intervalMs);

    return () => clearInterval(polling);
  }, [simulation?.running]);

  useEffect(() => {
    initializeAnimators(routesForMap);
    return () => {
      Object.values(animatorsRef.current).forEach((animator) => animator.pause());
    };
  }, [routesForMap, initializeAnimators]);

  useEffect(() => {
    Object.values(animatorsRef.current).forEach((animator) => animator.setSpeed(playbackSpeed));
  }, [playbackSpeed]);

  useEffect(() => {
    if (!simulation?.truck_positions) {
      return;
    }
    if (!simulation.running || Object.keys(animatorsRef.current).length === 0) {
      setLiveTruckPositions(simulation.truck_positions);
    }
  }, [simulation]);

  const startPlayback = useCallback(async () => {
    try {
      const response = await postJson("/api/simulation/start", { speed_multiplier: playbackSpeed });
      setSimulation(response.simulation);

      Object.entries(animatorsRef.current).forEach(([truckId, animator]) => {
        animator.setSpeed(playbackSpeed);
        animator.play((position, state) => {
          setLiveTruckPositions((prev) => ({ ...prev, [truckId]: position }));
          setLiveRouteProgress((prev) => ({ ...prev, [truckId]: state.progress }));
        });
      });
      pushToast("success", "Simulation started");
    } catch (error) {
      pushToast("error", `Unable to start simulation: ${error.message}`);
    }
  }, [playbackSpeed, pushToast]);

  const pausePlayback = useCallback(async () => {
    try {
      const response = await postJson("/api/simulation/stop", {});
      setSimulation(response.simulation);
      Object.values(animatorsRef.current).forEach((animator) => animator.pause());
      pushToast("success", "Simulation paused");
    } catch (error) {
      pushToast("error", `Unable to pause simulation: ${error.message}`);
    }
  }, [pushToast]);

  const replayPlayback = useCallback(() => {
    Object.values(animatorsRef.current).forEach((animator) => {
      animator.pause();
      animator.reset();
    });
    initializeAnimators(routesForMap);
  }, [initializeAnimators, routesForMap]);

  const tickSimulation = useCallback(async (dtSeconds) => {
    try {
      const response = await postJson("/api/simulation/tick", { dt_seconds: dtSeconds });
      setSimulation(response.simulation);
    } catch (error) {
      pushToast("error", `Simulation tick failed: ${error.message}`);
    }
  }, [pushToast]);

  const injectEvent = useCallback(async (eventType, severity, detail) => {
    try {
      const response = await postJson("/api/simulation/inject", { event_type: eventType, severity, detail });
      setSimulation(response.simulation);
      pushToast("success", `${eventType.replace(/_/g, " ")} injected`);
    } catch (error) {
      pushToast("error", `Event injection failed: ${error.message}`);
    }
  }, [pushToast]);

  const triggerReoptimization = useCallback(async () => {
    setActionLoading(true);
    try {
      const response = await postJson("/api/simulation/reoptimize", {});
      if (response.snapshot) {
        applySnapshot(response.snapshot);
      } else {
        await refreshData();
      }
      setStressResult(null);
      setLastActionMessage("Reoptimization completed");
    } finally {
      setActionLoading(false);
    }
  }, [applySnapshot, refreshData]);

  const runMutation = useCallback(
    async (action, successMessage) => {
      setActionLoading(true);
      try {
        const response = await action();
        if (response?.snapshot) {
          applySnapshot(response.snapshot);
        } else {
          await refreshData();
        }
        if (successMessage) {
          setLastActionMessage(successMessage);
          pushToast("success", successMessage);
        }
        return response;
      } catch (error) {
        pushToast("error", error.message);
        throw error;
      } finally {
        setActionLoading(false);
      }
    },
    [applySnapshot, refreshData, pushToast]
  );

  const relocateDepot = useCallback(
    async (lat, lng) => {
      await runMutation(() => postJson("/api/operations/depot/relocate", { lat, lng }), "Depot relocated and routes reoptimized");
    },
    [runMutation]
  );

  const addPickupPoint = useCallback(
    async ({ lat, lng, demandKg = 450, urgency = 75, zoneId = null }) => {
      await runMutation(
        () =>
          postJson("/api/operations/pickups/add", {
            lat,
            lng,
            demand_kg: demandKg,
            urgency,
            zone_id: zoneId
          }),
        "Pickup added and optimization refreshed"
      );
    },
    [runMutation]
  );

  const addTruck = useCallback(
    async ({ capacityKg = 2800, speedMps = 8.0 } = {}) => {
      await runMutation(
        () =>
          postJson("/api/operations/trucks/add", {
            capacity_kg: capacityKg,
            speed_mps: speedMps
          }),
        "Truck added and fleet rebalanced"
      );
    },
    [runMutation]
  );

  const removeTruck = useCallback(
    async (truckId) => {
      await runMutation(() => postJson("/api/operations/trucks/remove", { truck_id: truckId }), "Truck removed and routes recalculated");
    },
    [runMutation]
  );

  const updateTruckCapacity = useCallback(
    async (truckId, capacityKg) => {
      await runMutation(
        () => postJson("/api/operations/trucks/capacity", { truck_id: truckId, capacity_kg: capacityKg }),
        "Truck capacity updated"
      );
    },
    [runMutation]
  );

  const updateFleetSize = useCallback(
    async (size, defaultCapacityKg = 2800) => {
      await runMutation(
        () => postJson("/api/operations/fleet/size", { size, default_capacity_kg: defaultCapacityKg }),
        "Fleet size updated"
      );
    },
    [runMutation]
  );

  const selectCity = useCallback(
    async (city) => {
      await runMutation(() => postJson("/api/operations/city/select", { city }), `City switched to ${city}`);
    },
    [runMutation]
  );

  const setOptimizationStrategy = useCallback(
    async (strategy) => {
      await runMutation(() => postJson("/api/operations/strategy/set", { strategy }), `Strategy set to ${strategy}`);
    },
    [runMutation]
  );

  const setRoutingMode = useCallback(
    async (nextMode) => {
      const normalized = nextMode === "naive" ? "naive" : "optimized";
      await setOptimizationStrategy(normalized === "naive" ? "naive" : "optimized");
    },
    [setOptimizationStrategy]
  );

  const setObjectiveWeights = useCallback(
    async (weights) => {
      await runMutation(() => postJson("/api/operations/objectives/set", { weights }), "Objective weights updated");
    },
    [runMutation]
  );

  const runStressTest = useCallback(async (numPoints, numTrucks) => {
    setActionLoading(true);
    try {
      const response = await postJson("/api/stress/run", { num_points: numPoints, num_trucks: numTrucks });
      if (response.snapshot) {
        applySnapshot(response.snapshot);
      }
      setStressResult(response);
      setAllExperimentResults(null);
      setLastActionMessage(`Stress run: ${numPoints} points / ${numTrucks} trucks`);
      pushToast("success", `Stress scenario executed (${numPoints} points, ${numTrucks} trucks)`);
    } catch (error) {
      pushToast("error", `Stress run failed: ${error.message}`);
    } finally {
      setActionLoading(false);
    }
  }, [applySnapshot, pushToast]);

  const runPredefinedExperiment = useCallback(async (testId) => {
    setActionLoading(true);
    try {
      const response = await postJson("/api/experiments/run", { test_id: testId });
      if (response.snapshot) {
        applySnapshot(response.snapshot);
      }
      setStressResult(response);
      setAllExperimentResults(null);
      const label = response?.experiment?.label || testId;
      setLastActionMessage(`${label} executed`);
      pushToast("success", `${label}: ${response?.setup?.num_trucks || "?"} trucks / ${response?.setup?.num_points || "?"} points`);
    } catch (error) {
      pushToast("error", `Experiment failed: ${error.message}`);
    } finally {
      setActionLoading(false);
    }
  }, [applySnapshot, pushToast]);

  const runAllRequiredExperiments = useCallback(async () => {
    setActionLoading(true);
    try {
      const response = await postJson("/api/experiments/run-all", {});
      if (response.snapshot) {
        applySnapshot(response.snapshot);
      }
      setAllExperimentResults(response);
      const results = response?.results || [];
      setStressResult(results.length ? results[results.length - 1] : null);
      setLastActionMessage("All required experiments completed");
      pushToast("success", `Ran ${response?.summary?.tests_run || 0} required tests`);
    } catch (error) {
      pushToast("error", `Batch experiments failed: ${error.message}`);
    } finally {
      setActionLoading(false);
    }
  }, [applySnapshot, pushToast]);

  const applyScenario = useCallback(
    async (scenarioInput) => {
      const payload = {
        name: scenarioInput.name,
        trucks: scenarioInput.trucks,
        capacity_multiplier: scenarioInput.capacityMultiplier,
        frequency_per_day: scenarioInput.frequencyPerDay,
        weights: scenarioInput.weights
      };
      await runMutation(() => postJson("/api/operations/scenario/apply", payload), `Scenario applied: ${scenarioInput.name}`);
      setScenario(scenarioInput);
    },
    [runMutation]
  );

  const saveScenario = useCallback((nextScenario) => {
    const enriched = { ...nextScenario, id: `${nextScenario.name}-${Date.now()}` };
    setScenarios((prev) => [...prev, enriched]);
  }, []);

  const loadScenario = useCallback(
    async (id) => {
      const selected = scenarios.find((item) => item.id === id);
      if (selected) {
        await applyScenario(selected);
      }
    },
    [applyScenario, scenarios]
  );

  const value = useMemo(
    () => ({
      mode,
      setRoutingMode,
      darkMode,
      setDarkMode,
      loading,
      actionLoading,
      lastActionMessage,
      notifications,
      dismissToast,
      dataset,
      meta,
      stressResult,
      allExperimentResults,
      niveau1: levels.niveau1,
      niveau2: levels.niveau2,
      niveau3: levels.niveau3,
      niveau4: levels.niveau4,
      niveau5: levels.niveau5,
      simulation,
      routesForMap,
      liveTruckPositions,
      liveRouteProgress,
      playbackSpeed,
      setPlaybackSpeed,
      startPlayback,
      pausePlayback,
      replayPlayback,
      scenario,
      scenarios,
      saveScenario,
      loadScenario,
      applyScenario,
      refreshData,
      tickSimulation,
      injectEvent,
      triggerReoptimization,
      relocateDepot,
      addPickupPoint,
      addTruck,
      removeTruck,
      updateTruckCapacity,
      updateFleetSize,
      selectCity,
      setOptimizationStrategy,
      setObjectiveWeights,
      runStressTest,
      runPredefinedExperiment,
      runAllRequiredExperiments
    }),
    [
      mode,
      darkMode,
      loading,
      actionLoading,
      lastActionMessage,
      notifications,
      dismissToast,
      dataset,
      meta,
      stressResult,
      allExperimentResults,
      levels,
      simulation,
      routesForMap,
      liveTruckPositions,
      liveRouteProgress,
      playbackSpeed,
      startPlayback,
      pausePlayback,
      replayPlayback,
      scenario,
      scenarios,
      saveScenario,
      loadScenario,
      applyScenario,
      refreshData,
      tickSimulation,
      injectEvent,
      triggerReoptimization,
      relocateDepot,
      addPickupPoint,
      addTruck,
      removeTruck,
      updateTruckCapacity,
      updateFleetSize,
      selectCity,
      setOptimizationStrategy,
      setRoutingMode,
      setObjectiveWeights,
      runStressTest,
      runPredefinedExperiment,
      runAllRequiredExperiments
    ]
  );

  return <AppDataContext.Provider value={value}>{children}</AppDataContext.Provider>;
}

export function useAppData() {
  const value = useContext(AppDataContext);
  if (!value) {
    throw new Error("useAppData must be used within AppDataProvider");
  }
  return value;
}
