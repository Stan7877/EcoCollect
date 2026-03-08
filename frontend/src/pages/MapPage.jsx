import { useEffect, useMemo, useRef, useState } from "react";
import {
  CircleMarker,
  LayersControl,
  MapContainer,
  Marker,
  Pane,
  Polyline,
  TileLayer,
  Tooltip,
  useMap,
  useMapEvents
} from "react-leaflet";
import L from "leaflet";
import ActionButton from "../components/ActionButton";
import { useAppData } from "../context/AppDataContext";
import PerformanceChart from "../components/PerformanceChart";

const depotIcon = new L.DivIcon({ className: "depot-pin", html: "<div></div>", iconSize: [18, 18], iconAnchor: [9, 9] });
function makeTruckIcon(bearingDeg = 0) {
  return new L.DivIcon({
    className: "truck-pin",
    html: `<div class="truck-marker" style="transform: rotate(${bearingDeg.toFixed(1)}deg)"></div>`,
    iconSize: [18, 18],
    iconAnchor: [9, 9]
  });
}

function MapInteractionLayer({ relocationMode, addPointMode, onRelocate, onAddPoint }) {
  useMapEvents({
    click(event) {
      if (relocationMode) {
        onRelocate(event.latlng);
      }
      if (addPointMode) {
        onAddPoint(event.latlng);
      }
    }
  });
  return null;
}

function AutoFocusRoute({ activeRoute, enabled }) {
  const map = useMap();

  useEffect(() => {
    if (!enabled || !activeRoute?.length) {
      return;
    }
    const latlngs = activeRoute.map(([lng, lat]) => [lat, lng]);
    map.fitBounds(latlngs, { padding: [40, 40] });
  }, [activeRoute, enabled, map]);

  return null;
}

function MapCenterUpdater({ depot }) {
  const map = useMap();

  useEffect(() => {
    if (!depot) {
      return;
    }
    map.setView([depot.lat, depot.lng], map.getZoom(), { animate: true });
  }, [depot, map]);

  return null;
}

function clusteredRouteColor(index) {
  const colors = ["#7ec8f8", "#8ad08a", "#e7a35a", "#d87f9f", "#8f9df2"];
  return colors[index % colors.length];
}

function toLeafletCoordinates(geometry, progress = 1) {
  const coordinates = geometry?.coordinates || [];
  const visibleCount = Math.max(2, Math.floor(coordinates.length * progress));
  return coordinates.slice(0, visibleCount).map(([lng, lat]) => [lat, lng]);
}

export default function MapPage() {
  const {
    mode,
    niveau1,
    niveau4,
    dataset,
    routesForMap,
    liveTruckPositions,
    liveRouteProgress,
    playbackSpeed,
    setPlaybackSpeed,
    startPlayback,
    pausePlayback,
    replayPlayback,
    actionLoading,
    relocateDepot,
    addPickupPoint,
    addTruck,
    removeTruck,
    updateTruckCapacity,
    updateFleetSize
  } = useAppData();

  const [selectedRoute, setSelectedRoute] = useState(null);
  const [selectedPoint, setSelectedPoint] = useState(null);
  const [hoveredRouteId, setHoveredRouteId] = useState(null);
  const [clusteringView, setClusteringView] = useState(false);
  const [relocationMode, setRelocationMode] = useState(false);
  const [addPointMode, setAddPointMode] = useState(false);
  const [compareMode, setCompareMode] = useState(false);
  const [autoZoom, setAutoZoom] = useState(true);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [showAnalytics, setShowAnalytics] = useState(false);
  const [fleetSizeDraft, setFleetSizeDraft] = useState(3);
  const [truckBearings, setTruckBearings] = useState({});
  const previousPositionsRef = useRef({});

  const depot = niveau1?.nodes?.find((node) => node.id === "DEPOT");
  const mapCenter = depot ? [depot.lat, depot.lng] : [33.5731, -7.5898];
  const points = useMemo(() => niveau1?.nodes?.filter((node) => node.id !== "DEPOT") || [], [niveau1]);
  const fleetTrucks = dataset?.trucks || [];
  const failedRoutes = Number(niveau4?.performance?.failed_routes || 0);
  const successRate = Number(niveau4?.performance?.routing_success_rate_pct || 0);

  useEffect(() => {
    setFleetSizeDraft(Math.max(1, fleetTrucks.length || 1));
  }, [fleetTrucks.length]);

  useEffect(() => {
    if (!selectedRoute) {
      return;
    }
    const updated = routesForMap.find((route) => route.truck_id === selectedRoute.truck_id);
    setSelectedRoute(updated || null);
  }, [routesForMap]);

  useEffect(() => {
    setTruckBearings((prev) => {
      const next = { ...prev };
      Object.entries(liveTruckPositions).forEach(([truckId, pos]) => {
        const prior = previousPositionsRef.current[truckId];
        if (prior) {
          const dLng = pos.lng - prior.lng;
          const dLat = pos.lat - prior.lat;
          if (Math.abs(dLng) + Math.abs(dLat) > 0.00001) {
            next[truckId] = (Math.atan2(dLng, dLat) * 180) / Math.PI;
          }
        } else {
          next[truckId] = next[truckId] || 0;
        }
        previousPositionsRef.current[truckId] = { lat: pos.lat, lng: pos.lng };
      });
      return next;
    });
  }, [liveTruckPositions]);

  async function handleRelocateDepot(latlng) {
    await relocateDepot(latlng.lat, latlng.lng);
    setRelocationMode(false);
  }

  async function handleAddPickup(latlng) {
    await addPickupPoint({ lat: latlng.lat, lng: latlng.lng, urgency: 76, demandKg: 430 });
    setAddPointMode(false);
  }

  async function handleRemoveTruck() {
    const latest = fleetTrucks[fleetTrucks.length - 1];
    if (latest) {
      await removeTruck(latest.id);
    }
  }

  const activeRouteGeometry = selectedRoute
    ? mode === "naive"
      ? selectedRoute.naive_routing_success
        ? selectedRoute.naive_geometry?.coordinates || []
        : []
      : selectedRoute.optimized_routing_success
        ? selectedRoute.optimized_geometry?.coordinates || []
        : []
    : null;

  return (
    <div className={isFullscreen ? "map-layout upgraded fullscreen" : "map-layout upgraded"}>
      <div className="map-controls wrap">
        <ActionButton onClick={startPlayback}>Start Tracking</ActionButton>
        <ActionButton onClick={pausePlayback}>Pause</ActionButton>
        <ActionButton onClick={replayPlayback}>Replay</ActionButton>
        <ActionButton selected={compareMode} onClick={() => setCompareMode((v) => !v)}>Side-by-side</ActionButton>
        <ActionButton selected={clusteringView} onClick={() => setClusteringView((v) => !v)}>Route Clustering</ActionButton>
        <ActionButton selected={autoZoom} onClick={() => setAutoZoom((v) => !v)}>Auto Zoom</ActionButton>
        <ActionButton selected={isFullscreen} onClick={() => setIsFullscreen((v) => !v)}>Fullscreen</ActionButton>
        <ActionButton selected={showAnalytics} onClick={() => setShowAnalytics((v) => !v)}>Analytics</ActionButton>
        <ActionButton
          loading={actionLoading && relocationMode}
          selected={relocationMode}
          onClick={() =>
            setRelocationMode((v) => {
              const next = !v;
              if (next) {
                setAddPointMode(false);
              }
              return next;
            })
          }
        >
          Relocate Depot
        </ActionButton>
        <ActionButton
          loading={actionLoading && addPointMode}
          selected={addPointMode}
          onClick={() =>
            setAddPointMode((v) => {
              const next = !v;
              if (next) {
                setRelocationMode(false);
              }
              return next;
            })
          }
        >
          Add Pickup Point
        </ActionButton>
        <div className="speed-group">
          {[1, 5, 20, 50].map((value) => (
            <ActionButton key={value} selected={value === playbackSpeed} onClick={() => setPlaybackSpeed(value)}>
              {value}x
            </ActionButton>
          ))}
        </div>
      </div>

      <MapContainer center={mapCenter} zoom={12} className="map-panel">
        <MapInteractionLayer
          relocationMode={relocationMode}
          addPointMode={addPointMode}
          onRelocate={handleRelocateDepot}
          onAddPoint={handleAddPickup}
        />
        <AutoFocusRoute activeRoute={activeRouteGeometry} enabled={autoZoom} />
        <MapCenterUpdater depot={depot} />

        <LayersControl position="topright">
          <LayersControl.BaseLayer checked name="OSM">
            <TileLayer attribution='&copy; OpenStreetMap contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
          </LayersControl.BaseLayer>

          <LayersControl.Overlay checked name="Depot">
            <Pane name="depotPane" style={{ zIndex: 510 }}>
              {depot && (
                <Marker pane="depotPane" position={[depot.lat, depot.lng]} icon={depotIcon}>
                  <Tooltip>{depot.name}</Tooltip>
                </Marker>
              )}
            </Pane>
          </LayersControl.Overlay>

          <LayersControl.Overlay checked name="Pickup Points">
            <Pane name="pointsPane" style={{ zIndex: 560 }}>
              {points.map((point) => (
                <CircleMarker
                  key={point.id}
                  pane="pointsPane"
                  center={[point.lat, point.lng]}
                  radius={7}
                  pathOptions={{ color: point.urgency >= 90 ? "#ff5959" : point.urgency >= 70 ? "#e7a35a" : "#69d28b" }}
                  eventHandlers={{ click: () => setSelectedPoint(point) }}
                >
                  <Tooltip>{point.name} ({point.id})</Tooltip>
                </CircleMarker>
              ))}
            </Pane>
          </LayersControl.Overlay>

          <LayersControl.Overlay checked name="Routes">
            <Pane name="routesPane" style={{ zIndex: 700 }}>
              {routesForMap.map((route, idx) => {
                const progress = liveRouteProgress[route.truck_id] ?? 1;
                const optimized = route.optimized_geometry || { type: "LineString", coordinates: [] };
                const naive = route.naive_geometry || { type: "LineString", coordinates: [] };
                const isHovered = hoveredRouteId === route.truck_id;
                const color = clusteredRouteColor(idx); // Always distinct colors for each truck
                const optimizedReady = Boolean(route.optimized_routing_success && (optimized?.coordinates || []).length >= 2);
                const naiveReady = Boolean(route.naive_routing_success && (naive?.coordinates || []).length >= 2);

                if (compareMode) {
                  if (!optimizedReady && !naiveReady) {
                    return null;
                  }
                  return [
                    optimizedReady ? (
                      <Polyline
                        key={`${route.truck_id}-opt`}
                        pane="routesPane"
                        positions={toLeafletCoordinates(optimized, progress)}
                        pathOptions={{ color, weight: isHovered ? 8 : 5, opacity: isHovered ? 1.0 : 0.8 }}
                        eventHandlers={{
                          click: () => setSelectedRoute(route),
                          mouseover: () => setHoveredRouteId(route.truck_id),
                          mouseout: () => setHoveredRouteId(null)
                        }}
                      />
                    ) : null,
                    naiveReady ? (
                      <Polyline
                        key={`${route.truck_id}-naive`}
                        pane="routesPane"
                        positions={toLeafletCoordinates(naive, progress)}
                        pathOptions={{ color: "#f29f6f", weight: isHovered ? 6 : 3, dashArray: "6 6", opacity: isHovered ? 1.0 : 0.6 }}
                        eventHandlers={{
                          click: () => setSelectedRoute(route),
                          mouseover: () => setHoveredRouteId(route.truck_id),
                          mouseout: () => setHoveredRouteId(null)
                        }}
                      />
                    ) : null,
                  ];
                }

                const currentGeometry = mode === "naive" ? naive : optimized;
                const routeReady = mode === "naive" ? naiveReady : optimizedReady;
                if (!routeReady) {
                  return null;
                }
                return (
                  <Polyline
                    key={route.truck_id}
                    pane="routesPane"
                    positions={toLeafletCoordinates(currentGeometry, progress)}
                    pathOptions={{ color: color, weight: isHovered ? 8 : 5, opacity: isHovered ? 1.0 : 0.8 }}
                    eventHandlers={{
                      click: () => setSelectedRoute(route),
                      mouseover: () => setHoveredRouteId(route.truck_id),
                      mouseout: () => setHoveredRouteId(null)
                    }}
                  />
                );
              })}
            </Pane>
          </LayersControl.Overlay>

          <LayersControl.Overlay checked name="Trucks">
            <Pane name="trucksPane" style={{ zIndex: 650 }}>
              {Object.entries(liveTruckPositions).map(([truckId, pos]) => (
                <Marker
                  key={truckId}
                  pane="trucksPane"
                  position={[pos.lat, pos.lng]}
                  icon={makeTruckIcon(truckBearings[truckId] || 0)}
                >
                  <Tooltip>Truck {truckId}</Tooltip>
                </Marker>
              ))}
            </Pane>
          </LayersControl.Overlay>
        </LayersControl>
      </MapContainer>

      <aside className="detail-panel stack-gap">
        <h3>Map Intelligence Panel</h3>
        <p>Mode: {mode === "optimized" ? "Optimized" : "Naive"}</p>
        <p>Depot: {depot ? `${depot.lat.toFixed(5)}, ${depot.lng.toFixed(5)}` : "n/a"}</p>
        <p>
          Land bounds: {dataset?.land_bounds ? `${dataset.land_bounds.lat_min.toFixed(2)}..${dataset.land_bounds.lat_max.toFixed(2)} / ${dataset.land_bounds.lng_min.toFixed(2)}..${dataset.land_bounds.lng_max.toFixed(2)}` : "n/a"}
        </p>
        <p>Routing success: {successRate.toFixed(1)}%</p>
        {failedRoutes > 0 && <p className="routing-error">OSRM failed for {failedRoutes} route(s). Failed routes are not rendered.</p>}

        <section className="panel fleet-mini">
          <h4>Truck Tracking</h4>
          <div className="stack-gap">
            {fleetTrucks.map((truck) => {
              const route = (niveau4?.routes || []).find((item) => item.truck_id === truck.id);
              const util = route && route.capacity_kg > 0 ? (route.load_kg / route.capacity_kg) * 100 : 0;
              const progress = (liveRouteProgress[truck.id] || 0) * 100;
              return (
                <div key={truck.id} className="fleet-row">
                  <span>{truck.id}</span>
                  <span>{util.toFixed(1)}% util</span>
                  <span>{progress.toFixed(0)}% route</span>
                </div>
              );
            })}
          </div>
        </section>

        <section className="panel fleet-mini">
          <h4>Dynamic Fleet Controls</h4>
          <div className="row-gap">
            <ActionButton loading={actionLoading} onClick={() => addTruck({ capacityKg: 2800, speedMps: 8.1 })}>Add Truck</ActionButton>
            <ActionButton loading={actionLoading} onClick={handleRemoveTruck} disabled={fleetTrucks.length <= 1}>Remove Truck</ActionButton>
          </div>
          <div className="row-gap">
            <label>Fleet size</label>
            <input type="number" min="1" value={fleetSizeDraft} onChange={(e) => setFleetSizeDraft(Number(e.target.value))} />
            <ActionButton loading={actionLoading} onClick={() => updateFleetSize(fleetSizeDraft)}>Apply</ActionButton>
          </div>
          <div className="stack-gap">
            {fleetTrucks.map((truck) => (
              <div key={truck.id} className="fleet-row">
                <span>{truck.id}</span>
                <input
                  type="number"
                  min="1000"
                  defaultValue={Math.round(truck.capacity_kg)}
                  onBlur={(e) => updateTruckCapacity(truck.id, Number(e.target.value))}
                />
                <span>{Math.round(truck.capacity_kg)} kg</span>
              </div>
            ))}
          </div>
        </section>

        {selectedRoute && (
          <section className="panel">
            <h4>Route Detail</h4>
            <div className="metric-rows">
              <div><span>Truck</span><strong>{selectedRoute.truck_id}</strong></div>
              <div><span>Routing status</span><strong>{selectedRoute.routing_success ? "OSRM OK" : "OSRM failed"}</strong></div>
              <div><span>Road distance</span><strong>{selectedRoute.routing_success ? `${(selectedRoute.road_distance_m / 1000).toFixed(2)} km` : "n/a"}</strong></div>
              <div><span>Duration</span><strong>{selectedRoute.routing_success ? `${(selectedRoute.road_duration_s / 60).toFixed(1)} min` : "n/a"}</strong></div>
              <div><span>Improvement</span><strong>{selectedRoute.improvement_pct}%</strong></div>
              {!selectedRoute.routing_success && <div><span>Error</span><strong>{selectedRoute.routing_error || "Unknown routing failure"}</strong></div>}
            </div>
          </section>
        )}

        {selectedPoint && (
          <section className="panel">
            <h4>Pickup Detail</h4>
            <div className="metric-rows">
              <div><span>ID</span><strong>{selectedPoint.id}</strong></div>
              <div><span>Name</span><strong>{selectedPoint.name}</strong></div>
              <div><span>Bins</span><strong>{selectedPoint.number_of_bins || "n/a"}</strong></div>
              <div><span>Total Weight</span><strong>{selectedPoint.total_weight_kg ? `${selectedPoint.total_weight_kg} kg` : `${selectedPoint.demand_kg} kg`}</strong></div>
              <div><span>Urgency</span><strong>{selectedPoint.urgency}%</strong></div>
              <div><span>Demand</span><strong>{selectedPoint.demand_kg} kg</strong></div>
            </div>
          </section>
        )}
      </aside>

      {showAnalytics && (
        <div className="analytics-modal-backdrop" onClick={() => setShowAnalytics(false)} style={{ position: "fixed", top: 0, left: 0, right: 0, bottom: 0, backgroundColor: "rgba(0,0,0,0.75)", zIndex: 9999, display: "flex", justifyContent: "center", alignItems: "center" }}>
          <div className="analytics-modal-content" onClick={e => e.stopPropagation()} style={{ backgroundColor: "#1e2130", width: "80%", maxWidth: "900px", padding: "20px", borderRadius: "12px", boxShadow: "0 10px 25px rgba(0,0,0,0.5)" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "15px", paddingBottom: "10px", borderBottom: "1px solid rgba(255,255,255,0.1)" }}>
              <h2 style={{ color: "white", margin: 0 }}>Simulation Analytics</h2>
              <button onClick={() => setShowAnalytics(false)} style={{ background: "transparent", color: "white", border: "none", fontSize: "28px", cursor: "pointer", lineHeight: "1" }}>&times;</button>
            </div>
            <PerformanceChart metricsData={niveau4?.performance?.per_truck_metrics || []} />
          </div>
        </div>
      )}
    </div>
  );
}
