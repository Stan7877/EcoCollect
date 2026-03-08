from __future__ import annotations

import logging
from datetime import datetime, timezone
from time import perf_counter

from backend.core.config import settings
from backend.models.entities import PipelineState
from backend.services.data_service import DataService
from backend.services.level1_service import Level1Service
from backend.services.level2_service import Level2Service
from backend.services.level3_service import Level3Service
from backend.services.level4_service import Level4Service
from backend.services.level5_service import Level5Service
from backend.services.simulation_service import SimulationService
from backend.routing.routing_service import RoutingError

logger = logging.getLogger(__name__)


class PipelineService:
    def __init__(self) -> None:
        self.state = PipelineState()
        self.last_run_metrics: dict[str, float | dict[str, float]] = {"levels_ms": {}, "total_ms": 0.0}
        self.data_service = DataService()
        self.data_service.reset_to_demo_data(truck_count=2)
        self.level1 = Level1Service(self.data_service)
        self.level2 = Level2Service(self.data_service)
        self.level3 = Level3Service(self.data_service, self.level2)
        self.level4 = Level4Service(self.data_service, self.level2)
        self.level5 = Level5Service(self.data_service, self.level4)
        self.simulation = SimulationService()

    def _snap_coordinate(self, lat: float, lng: float) -> tuple[float, float]:
        if not settings.osrm_snap_to_road:
            return float(lat), float(lng)
        try:
            snapped = self.level4.routing_service.nearest(lat=lat, lng=lng)
            return float(snapped["lat"]), float(snapped["lng"])
        except (RoutingError, KeyError, TypeError, ValueError):
            logger.warning("Unable to snap coordinate to road; keeping original coordinate")
            return float(lat), float(lng)

    def run_all(self) -> PipelineState:
        self.state.errors = []
        level_metrics: dict[str, float] = {}
        t0 = perf_counter()
        lvl2_result: dict | None = None
        lvl4_result: dict | None = None

        for key in ["niveau1", "niveau2", "niveau3", "niveau4", "niveau5"]:
            try:
                level_start = perf_counter()
                if key == "niveau1":
                    result = self.level1.run()
                elif key == "niveau2":
                    result = self.level2.run()
                    lvl2_result = result
                elif key == "niveau3":
                    result = self.level3.run(level2_result=lvl2_result)
                elif key == "niveau4":
                    result = self.level4.run(level2_result=lvl2_result)
                    lvl4_result = result
                else:
                    result = self.level5.run(level4_result=lvl4_result)

                level_metrics[key] = (perf_counter() - level_start) * 1000.0
                result["generated_at"] = datetime.now(timezone.utc).isoformat()
                setattr(self.state, key, result)
            except Exception as exc:  # pylint: disable=broad-except
                level_metrics[key] = (perf_counter() - level_start) * 1000.0
                logger.exception("Failed to execute %s", key)
                self.state.errors.append(f"{key}: {exc}")
                setattr(self.state, key, {"error": str(exc), "generated_at": datetime.now(timezone.utc).isoformat()})

        self.last_run_metrics = {
            "levels_ms": {k: round(v, 2) for k, v in level_metrics.items()},
            "total_ms": round((perf_counter() - t0) * 1000.0, 2),
        }
        self._sync_simulation_with_routes()
        self.state.initialized = True
        return self.state

    def _sync_simulation_with_routes(self) -> None:
        routes = (self.state.niveau4 or {}).get("routes", [])
        positions = {}
        for route in routes:
            coords = route.get("geometry", {}).get("coordinates", [])
            if coords:
                lng, lat = coords[0]
                positions[route["truck_id"]] = {"lat": float(lat), "lng": float(lng)}

        data = self.data_service.snapshot()
        depot = data.get("depot", {})
        depot_pos = {
            "lat": float(depot.get("lat", 0.0)),
            "lng": float(depot.get("lng", 0.0)),
        }
        for truck in data.get("trucks", []):
            positions.setdefault(truck["id"], depot_pos)
        self.simulation.state.truck_positions = positions

    def get_dataset(self) -> dict:
        return self.data_service.snapshot()

    def relocate_depot(self, lat: float, lng: float, name: str | None = None) -> dict:
        self.data_service.ensure_land_coordinate(lat, lng)
        snapped_lat, snapped_lng = self._snap_coordinate(lat, lng)
        depot = self.data_service.update_depot(lat=snapped_lat, lng=snapped_lng, name=name)
        self.run_all()
        return {"depot": depot, "status": "reoptimized"}

    def add_pickup(self, lat: float, lng: float, demand_kg: float, urgency: float, zone_id: str | None = None) -> dict:
        self.data_service.ensure_land_coordinate(lat, lng)
        snapped_lat, snapped_lng = self._snap_coordinate(lat, lng)
        point = self.data_service.add_pickup_point(
            lat=snapped_lat,
            lng=snapped_lng,
            demand_kg=demand_kg,
            urgency=urgency,
            zone_id=zone_id,
        )
        self.run_all()
        return {"point": point, "status": "reoptimized"}

    def add_truck(self, capacity_kg: float, speed_mps: float = 8.0) -> dict:
        truck = self.data_service.add_truck(capacity_kg=capacity_kg, speed_mps=speed_mps)
        self.run_all()
        return {"truck": truck, "status": "reoptimized"}

    def remove_truck(self, truck_id: str) -> dict:
        removed = self.data_service.remove_truck(truck_id=truck_id)
        if removed:
            self.run_all()
        return {"removed": removed, "truck_id": truck_id, "status": "reoptimized" if removed else "ignored"}

    def update_truck_capacity(self, truck_id: str, capacity_kg: float) -> dict:
        truck = self.data_service.update_truck_capacity(truck_id=truck_id, capacity_kg=capacity_kg)
        if truck:
            self.run_all()
            return {"truck": truck, "status": "reoptimized"}
        return {"truck": None, "status": "not_found"}

    def set_fleet_size(self, size: int, default_capacity_kg: float = 2800.0) -> dict:
        trucks = self.data_service.set_fleet_size(size=size, default_capacity_kg=default_capacity_kg)
        self.run_all()
        return {"trucks": trucks, "status": "reoptimized"}

    def set_city(self, city: str) -> dict:
        self.data_service.set_city(city)
        if settings.osrm_snap_to_road:
            self.data_service.snap_nodes_to_roads(snap_fn=self._snap_coordinate, max_points=50)
        self.run_all()
        return {"city": city, "status": "reoptimized"}

    def set_optimization_strategy(self, strategy: str) -> dict:
        active = self.data_service.set_optimization_strategy(strategy)
        self.run_all()
        return {"optimization_strategy": active, "status": "reoptimized"}

    def set_objective_weights(self, weights: dict[str, float]) -> dict:
        active = self.data_service.set_objective_weights(weights)
        self.run_all()
        return {"objective_weights": active, "status": "reoptimized"}

    def run_generated_experiment(self, num_points: int, num_trucks: int, seed: int = 42) -> dict:
        setup = self.data_service.generate_stress_dataset(num_points=num_points, num_trucks=num_trucks, seed=seed)
        snap_stats = {"snapped_depot": 0, "snapped_points": 0, "mode": "skipped_for_runtime"}
        self.run_all()
        return {
            "setup": setup,
            "snap": snap_stats,
            "performance": self.last_run_metrics,
            "vrp": (self.state.niveau4 or {}).get("performance", {}),
            "routing": (self.state.niveau4 or {}).get("performance", {}).get("routing_metrics", {}),
            "seed": int(seed),
        }

    def run_stress_test(self, num_points: int, num_trucks: int) -> dict:
        return self.run_generated_experiment(num_points=num_points, num_trucks=num_trucks, seed=42)

    def run_predefined_experiment(self, test_id: str) -> dict:
        experiment = self.data_service.apply_predefined_experiment(test_id=test_id)
        snap_stats = {"snapped_depot": 0, "snapped_points": 0, "mode": "skipped_for_runtime"}
        self.run_all()
        return {
            "experiment": experiment,
            "setup": {
                "num_points": int(experiment.get("points", 0)),
                "num_trucks": int(experiment.get("trucks", 0)),
                "seed": int(experiment.get("seed", 0)),
            },
            "snap": snap_stats,
            "performance": self.last_run_metrics,
            "vrp": (self.state.niveau4 or {}).get("performance", {}),
            "routing": (self.state.niveau4 or {}).get("performance", {}).get("routing_metrics", {}),
        }

    def run_required_experiments(self) -> dict:
        results = []
        for config in self.data_service.predefined_experiments():
            results.append(self.run_predefined_experiment(test_id=str(config["id"])))
        return {
            "results": results,
            "summary": {
                "tests_run": len(results),
                "total_runtime_ms": round(sum(float(result["performance"].get("total_ms", 0.0)) for result in results), 2),
            },
        }

    def apply_scenario(
        self,
        name: str,
        trucks: int,
        capacity_multiplier: float,
        frequency_per_day: int,
        weights: dict[str, float],
    ) -> dict:
        scenario = self.data_service.apply_scenario(
            name=name,
            trucks=trucks,
            capacity_multiplier=capacity_multiplier,
            frequency_per_day=frequency_per_day,
            weights=weights,
        )
        self.run_all()
        return {"scenario": scenario, "status": "reoptimized"}

    def status(self) -> dict:
        return {
            "initialized": self.state.initialized,
            "errors": self.state.errors,
            "performance": self.last_run_metrics,
            "levels": {
                "niveau1": self.state.niveau1 is not None,
                "niveau2": self.state.niveau2 is not None,
                "niveau3": self.state.niveau3 is not None,
                "niveau4": self.state.niveau4 is not None,
                "niveau5": self.state.niveau5 is not None,
            },
        }

    def snapshot(self) -> dict:
        return {
            "status": self.status(),
            "meta": {
                "available_cities": self.data_service.available_cities(),
                "available_strategies": ["optimized", "balanced", "naive"],
                "predefined_experiments": self.data_service.predefined_experiments(),
            },
            "dataset": self.get_dataset(),
            "simulation": self.simulation.status(),
            "levels": {
                "niveau1": self.state.niveau1,
                "niveau2": self.state.niveau2,
                "niveau3": self.state.niveau3,
                "niveau4": self.state.niveau4,
                "niveau5": self.state.niveau5,
            },
        }
