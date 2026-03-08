from __future__ import annotations

from time import perf_counter
from typing import Any

from backend.routing.routing_service import RoutingError, RoutingService
from backend.services.data_service import DataService
from backend.services.level2_service import Level2Service
from backend.utils.geo import haversine_distance_m


class Level4Service:
    def __init__(
        self,
        data_service: DataService | None = None,
        level2_service: Level2Service | None = None,
        routing_service: RoutingService | None = None,
    ) -> None:
        self.data_service = data_service or DataService()
        self.level2_service = level2_service or Level2Service(self.data_service)
        self.routing_service = routing_service or RoutingService()

    @staticmethod
    def _route_distance(points: list[dict[str, Any]]) -> float:
        total = 0.0
        for idx in range(len(points) - 1):
            total += haversine_distance_m(
                float(points[idx]["lat"]),
                float(points[idx]["lng"]),
                float(points[idx + 1]["lat"]),
                float(points[idx + 1]["lng"]),
            )
        return total

    def _nearest_neighbor(self, depot: dict[str, Any], targets: list[dict[str, Any]]) -> list[dict[str, Any]]:
        route = [depot]
        remaining = targets[:]
        current = depot

        while remaining:
            nxt = min(
                remaining,
                key=lambda point: haversine_distance_m(
                    float(current["lat"]),
                    float(current["lng"]),
                    float(point["lat"]),
                    float(point["lng"]),
                ),
            )
            route.append(nxt)
            remaining.remove(nxt)
            current = nxt

        route.append(depot)
        return route

    def _two_opt(self, route: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if len(route) <= 4:
            return route
        best = route[:]
        improved = True

        while improved:
            improved = False
            for i in range(1, len(best) - 2):
                for j in range(i + 1, len(best) - 1):
                    if j - i == 1:
                        continue
                    candidate = best[:]
                    candidate[i:j] = reversed(candidate[i:j])
                    if self._route_distance(candidate) + 1e-6 < self._route_distance(best):
                        best = candidate
                        improved = True
            route = best

        return best

    def _clarke_wright(self, depot: dict[str, Any], targets: list[dict[str, Any]], truck_caps: list[float]) -> list[list[dict[str, Any]]]:
        if not targets:
            return []
            
        routes = [[i] for i in range(len(targets))]
        loads = [float(t.get("demand_kg", 0.0)) for t in targets]
        
        d: dict[tuple[Any, Any], float] = {}
        for i, t in enumerate(targets):
            dist = haversine_distance_m(float(depot["lat"]), float(depot["lng"]), float(t["lat"]), float(t["lng"]))
            d[("D", i)] = dist
            d[(i, "D")] = dist
            
        for i in range(len(targets)):
            for j in range(i + 1, len(targets)):
                dist = haversine_distance_m(float(targets[i]["lat"]), float(targets[i]["lng"]), float(targets[j]["lat"]), float(targets[j]["lng"]))
                d[(i, j)] = dist
                d[(j, i)] = dist
                
        savings = []
        for i in range(len(targets)):
            for j in range(i + 1, len(targets)):
                sv = d[("D", i)] + d[("D", j)] - d[(i, j)]
                savings.append((sv, i, j))
                
        savings.sort(key=lambda x: x[0], reverse=True)
        node_route_idx = {i: i for i in range(len(targets))}
        max_cap = max(truck_caps) if truck_caps else 10000.0
        
        for sv, i, j in savings:
            ri = node_route_idx[i]
            rj = node_route_idx[j]
            
            if ri != rj:
                route_i = routes[ri]
                route_j = routes[rj]
                
                if (route_i[-1] == i and route_j[0] == j):
                    new_route = route_i + route_j
                elif (route_j[-1] == j and route_i[0] == i):
                    new_route = route_j + route_i
                elif (route_i[-1] == i and route_j[-1] == j):
                    new_route = route_i + list(reversed(route_j))
                elif (route_i[0] == i and route_j[0] == j):
                    new_route = list(reversed(route_i)) + route_j
                else:
                    new_route = None
                    
                if new_route:
                    combined_load = loads[ri] + loads[rj]
                    if combined_load <= max_cap:
                        routes[ri] = new_route
                        routes[rj] = []
                        loads[ri] = combined_load
                        loads[rj] = 0.0
                        for idx in new_route:
                            node_route_idx[idx] = ri

        final_routes_indices = [r for r in routes if r]
        return [[targets[idx] for idx in r] for r in final_routes_indices]

    def _resolve_road_route(self, ordered_points: list[dict[str, Any]]) -> dict[str, Any]:
        try:
            route_data = self.routing_service.route(ordered_points)
            coordinates = route_data.get("geometry", {}).get("coordinates", [])
            return {
                "success": True,
                "distance_m": float(route_data.get("distance_m", 0.0)),
                "duration_s": float(route_data.get("duration_s", 0.0)),
                "geometry": route_data.get("geometry", {"type": "LineString", "coordinates": []}),
                "legs": route_data.get("legs", []),
                "error": None,
                "point_count": len(coordinates),
            }
        except RoutingError as exc:
            return {
                "success": False,
                "distance_m": 0.0,
                "duration_s": 0.0,
                "geometry": {"type": "LineString", "coordinates": []},
                "legs": [],
                "error": str(exc),
                "point_count": 0,
            }

    @staticmethod
    def _collect_assignment_points(
        assignment: dict[str, Any],
        zone_by_id: dict[str, dict[str, Any]],
        point_by_id: dict[str, dict[str, Any]],
    ) -> list[dict[str, Any]]:
        point_ids = assignment.get("point_ids")
        if point_ids is None:
            point_ids = []
            for zone_id in assignment.get("zone_ids", []):
                zone = zone_by_id.get(zone_id, {})
                point_ids.extend(zone.get("point_ids", []))

        dedup: list[str] = []
        seen: set[str] = set()
        for pid in point_ids:
            pid_str = str(pid)
            if pid_str not in seen:
                seen.add(pid_str)
                dedup.append(pid_str)
        return [point_by_id[pid] for pid in dedup if pid in point_by_id]

    def run(self, level2_result: dict | None = None) -> dict:
        t0 = perf_counter()
        data = self.data_service.load()
        strategy = str(data.get("optimization_strategy", "optimized"))

        depot = data["depot"]
        point_by_id = {point["id"]: point for point in data.get("points", [])}
        zone_by_id = {zone["id"]: zone for zone in data.get("zones", [])}
        truck_by_id = {truck["id"]: truck for truck in data.get("trucks", [])}

        assignments_list: list[dict[str, Any]] = []

        if strategy == "clarke_wright":
            points_list = data.get("points", [])
            trucks_list = data.get("trucks", [])
            truck_caps = [float(t.get("capacity_kg", 0.0)) for t in trucks_list]
            cw_routes = self._clarke_wright(depot, points_list, truck_caps)
            
            sorted_trucks = sorted(trucks_list, key=lambda x: float(x.get("capacity_kg", 0.0)), reverse=True)
            def route_load(r: list[dict[str, Any]]) -> float: return sum(float(p.get("demand_kg", 0.0)) for p in r)
            cw_routes.sort(key=route_load, reverse=True)
            
            for i, truck in enumerate(sorted_trucks):
                targets: list[dict[str, Any]] = []
                if i < len(sorted_trucks) - 1:
                    if i < len(cw_routes):
                        targets = cw_routes[i]
                else:
                    for j in range(i, len(cw_routes)):
                        targets.extend(cw_routes[j])
                assignments_list.append({"truck_id": truck["id"], "targets": targets})
        else:
            lvl2 = level2_result or self.level2_service.run()
            for assignment in lvl2.get("assignments", []):
                truck_id = assignment["truck_id"]
                targets = self._collect_assignment_points(assignment, zone_by_id=zone_by_id, point_by_id=point_by_id)
                assignments_list.append({"truck_id": truck_id, "targets": targets})

        truck_routes: list[dict[str, Any]] = []
        per_truck_metrics: list[dict[str, Any]] = []
        successful_routes = 0
        failed_routes = 0
        optimized_distance_sum = 0.0
        naive_distance_sum = 0.0
        total_waste_kg = 0.0
        efficiency_values: list[float] = []

        for item in assignments_list:
            truck_id = item["truck_id"]
            targets = item["targets"]
            if not targets:
                continue

            naive_route = [depot, *targets, depot]
            if strategy == "naive":
                optimized_route = naive_route
            elif strategy == "balanced":
                optimized_route = self._nearest_neighbor(depot, targets)
            elif strategy == "clarke_wright":
                optimized_route = [depot, *targets, depot]
            else:
                optimized_route = self._two_opt(self._nearest_neighbor(depot, targets))

            naive_geo_distance = self._route_distance(naive_route)
            optimized_geo_distance = self._route_distance(optimized_route)
            improvement_pct = ((naive_geo_distance - optimized_geo_distance) / naive_geo_distance * 100.0) if naive_geo_distance > 0 else 0.0

            empty_road = {
                "success": False,
                "distance_m": 0.0,
                "duration_s": 0.0,
                "geometry": {"type": "LineString", "coordinates": []},
                "error": "not_computed_for_current_strategy",
                "point_count": 0,
            }
            if strategy == "naive":
                active_road = self._resolve_road_route(naive_route)
                naive_road = active_road
                optimized_road = empty_road
            else:
                active_road = self._resolve_road_route(optimized_route)
                optimized_road = active_road
                naive_road = empty_road

            if active_road["success"]:
                successful_routes += 1
            else:
                failed_routes += 1
            naive_distance_sum += naive_geo_distance
            optimized_distance_sum += optimized_geo_distance

            load_kg = round(sum(float(point.get("demand_kg", 0.0)) for point in targets), 2)
            capacity_kg = float(truck_by_id.get(truck_id, {}).get("capacity_kg", 0.0))
            distance_km = float(active_road["distance_m"]) / 1000.0 if float(active_road["distance_m"]) > 0 else 0.0
            tonnage_per_km = ((load_kg / 1000.0) / distance_km) if distance_km > 0 else 0.0
            total_waste_kg += load_kg
            efficiency_values.append(tonnage_per_km)

            truck_routes.append(
                {
                    "truck_id": truck_id,
                    "ordered_stops": [{"id": point["id"], "lat": point["lat"], "lng": point["lng"]} for point in optimized_route],
                    "ordered_stops_naive": [{"id": point["id"], "lat": point["lat"], "lng": point["lng"]} for point in naive_route],
                    "naive_distance_m": round(naive_geo_distance, 2),
                    "optimized_distance_m": round(optimized_geo_distance, 2),
                    "road_distance_m": round(float(active_road["distance_m"]), 2),
                    "road_duration_s": round(float(active_road["duration_s"]), 2),
                    "improvement_pct": round(improvement_pct, 2),
                    "capacity_respected": load_kg <= capacity_kg if capacity_kg > 0 else False,
                    "load_kg": load_kg,
                    "capacity_kg": round(capacity_kg, 2),
                    "route_distance_km": round(distance_km, 4),
                    "collected_waste_kg": load_kg,
                    "tonnage_per_km": round(tonnage_per_km, 4),
                    "geometry": active_road["geometry"],
                    "optimized_geometry": optimized_road["geometry"],
                    "naive_geometry": naive_road["geometry"],
                    "strategy_applied": "clarke_wright" if strategy == "clarke_wright" else ("nearest_neighbor_2opt" if strategy == "optimized" else ("nearest_neighbor" if strategy == "balanced" else "naive")),
                    "routing_success": bool(active_road["success"]),
                    "optimized_routing_success": bool(optimized_road["success"]),
                    "naive_routing_success": bool(naive_road["success"]),
                    "routing_error": active_road["error"],
                    "naive_routing_error": naive_road["error"],
                    "optimized_geometry_points": int(str(optimized_road["point_count"])),
                    "naive_geometry_points": int(str(naive_road["point_count"])),
                }
            )

            per_truck_metrics.append(
                {
                    "truck_id": truck_id,
                    "distance_km": round(distance_km, 3),
                    "waste_collected_kg": load_kg,
                    "tonnage_per_km": round(tonnage_per_km, 4),
                }
            )

        total_distance_m = sum(route["road_distance_m"] for route in truck_routes if route.get("routing_success"))
        total_distance_km = total_distance_m / 1000.0 if total_distance_m > 0 else 0.0
        average_efficiency = (sum(efficiency_values) / len(efficiency_values)) if efficiency_values else 0.0
        global_improvement = ((naive_distance_sum - optimized_distance_sum) / naive_distance_sum * 100.0) if naive_distance_sum > 0 else 0.0
        execution_ms = (perf_counter() - t0) * 1000.0

        return {
            "routes": truck_routes,
            "performance": {
                "strategy": strategy,
                "total_road_distance_m": round(total_distance_m, 2),
                "total_road_distance_km": round(total_distance_km, 3),
                "total_waste_kg": round(total_waste_kg, 2),
                "average_efficiency_ton_per_km": round(average_efficiency, 4),
                "per_truck_metrics": per_truck_metrics,
                "naive_distance_m": round(naive_distance_sum, 2),
                "optimized_distance_m": round(optimized_distance_sum, 2),
                "global_improvement_pct": round(global_improvement, 2),
                "target_improvement_15pct_met": global_improvement >= 15.0,
                "successful_routes": successful_routes,
                "failed_routes": failed_routes,
                "routing_success_rate_pct": round((successful_routes / len(truck_routes)) * 100.0, 2) if truck_routes else 0.0,
                "execution_time_ms": round(execution_ms, 2),
                "routing_metrics": self.routing_service.metrics(),
            },
        }
