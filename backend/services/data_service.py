from __future__ import annotations

import copy
import json
import random
from pathlib import Path
from typing import Any, Callable

from backend.core.config import settings

DEMO_CITY = "Casablanca"
DEMO_DEPOT = {"id": "DEPOT", "name": "Casablanca Depot", "lat": 33.5731, "lng": -7.5898, "urgency": 0.0}
DEMO_LAND_BOUNDS = {"lat_min": 33.53, "lat_max": 33.63, "lng_min": -7.67, "lng_max": -7.53}
DEMO_TIME_SLOTS = [
    {"id": "SLOT_MORNING", "start_hour": 6, "end_hour": 10},
    {"id": "SLOT_MIDDAY", "start_hour": 10, "end_hour": 14},
    {"id": "SLOT_AFTERNOON", "start_hour": 14, "end_hour": 18},
]
CITY_ANCHORS: list[dict[str, Any]] = [
    {"name": "Maarif", "lat": 33.5796, "lng": -7.6326},
    {"name": "Gauthier", "lat": 33.5892, "lng": -7.6265},
    {"name": "Sidi Belyout", "lat": 33.5958, "lng": -7.6164},
    {"name": "Habous", "lat": 33.5865, "lng": -7.6048},
    {"name": "Mers Sultan", "lat": 33.5790, "lng": -7.6115},
    {"name": "Roches Noires", "lat": 33.6017, "lng": -7.5759},
    {"name": "Belvedere", "lat": 33.5944, "lng": -7.5890},
    {"name": "Ain Sebaa", "lat": 33.6164, "lng": -7.5479},
    {"name": "Bourgogne", "lat": 33.5871, "lng": -7.6493},
    {"name": "Anfa", "lat": 33.5786, "lng": -7.6430},
    {"name": "Sidi Othmane", "lat": 33.5550, "lng": -7.5980},
    {"name": "Hay Hassani", "lat": 33.5609, "lng": -7.6730},
]
PREDEFINED_EXPERIMENTS: list[dict[str, Any]] = [
    {"id": "test1", "label": "TEST 1", "trucks": 5, "points": 50, "seed": 501},
    {"id": "test2", "label": "TEST 2", "trucks": 10, "points": 100, "seed": 1001},
    {"id": "test3", "label": "TEST 3", "trucks": 20, "points": 500, "seed": 5001},
]
PREDEFINED_EXPERIMENTS_MAP = {item["id"]: item for item in PREDEFINED_EXPERIMENTS}
DEMO_POINTS = [
    {
        "id": f"P{i + 1}",
        "name": anchor["name"],
        "lat": anchor["lat"],
        "lng": anchor["lng"],
        "number_of_bins": 2 if i % 2 == 0 else 3,
        "total_weight_kg": float(220 + (i % 5) * 55),
        "demand_kg": float(220 + (i % 5) * 55),
        "urgency": float(45 + (i % 6) * 7),
    }
    for i, anchor in enumerate(CITY_ANCHORS[:10])
]


class DataService:
    def __init__(self, data_file: Path | None = None) -> None:
        self.data_file = data_file or settings.data_file
        self._data: dict[str, Any] | None = None

    @staticmethod
    def _build_zones(points: list[dict[str, Any]], chunk_size: int = 8) -> list[dict[str, Any]]:
        zones: list[dict[str, Any]] = []
        size = max(1, int(chunk_size))
        for i in range(0, len(points), size):
            subset = points[i : i + size]
            zone_id = f"Z{(i // size) + 1}"
            zones.append(
                {
                    "id": zone_id,
                    "point_ids": [point["id"] for point in subset],
                    "expected_load_kg": round(float(sum(float(point.get("demand_kg", 0.0)) for point in subset)), 2),
                }
            )
        return zones

    @staticmethod
    def _build_default_trucks(count: int = 2, capacity_kg: float = 3200.0) -> list[dict[str, Any]]:
        size = max(1, int(count))
        return [
            {
                "id": f"T{index + 1}",
                "capacity_kg": float(max(1000.0, capacity_kg)),
                "zone_ids": [],
                "speed_mps": 8.0,
            }
            for index in range(size)
        ]

    @staticmethod
    def _sanitize_point(point: dict[str, Any], fallback_name: str = "Pickup") -> dict[str, Any]:
        sanitized = copy.deepcopy(point)
        bins = int(sanitized.get("number_of_bins", 2))
        bins = 2 if bins <= 2 else 3
        total_weight = float(sanitized.get("total_weight_kg", sanitized.get("demand_kg", 300.0)))
        total_weight = max(150.0, min(600.0, total_weight))
        urgency = float(sanitized.get("urgency", 45.0))
        sanitized["id"] = str(sanitized.get("id", "P0"))
        sanitized["name"] = str(sanitized.get("name", f"{fallback_name} {sanitized['id']}"))
        sanitized["lat"] = float(sanitized.get("lat", DEMO_DEPOT["lat"]))
        sanitized["lng"] = float(sanitized.get("lng", DEMO_DEPOT["lng"]))
        sanitized["number_of_bins"] = bins
        sanitized["total_weight_kg"] = round(total_weight, 2)
        sanitized["demand_kg"] = round(total_weight, 2)
        sanitized["urgency"] = round(max(0.0, min(100.0, urgency)), 2)
        return sanitized

    @classmethod
    def _demo_payload(cls, truck_count: int = 2) -> dict[str, Any]:
        points = [cls._sanitize_point(point, fallback_name="Demo Pickup") for point in DEMO_POINTS]
        zones = cls._build_zones(points, chunk_size=2)
        trucks = cls._build_default_trucks(count=truck_count, capacity_kg=3200.0)
        zone_ids = [zone["id"] for zone in zones]
        for truck in trucks:
            truck["zone_ids"] = zone_ids
        return {
            "city": DEMO_CITY,
            "depot": copy.deepcopy(DEMO_DEPOT),
            "points": points,
            "zones": zones,
            "trucks": trucks,
            "time_slots": copy.deepcopy(DEMO_TIME_SLOTS),
            "objective_weights": {"cost": 0.35, "co2": 0.25, "satisfaction": 0.40},
            "optimization_strategy": "optimized",
            "service_frequency_per_day": 1,
            "active_scenario": "demo_baseline",
            "dataset_source": "fixed_demo",
        }

    def _build_generated_dataset(
        self,
        num_points: int,
        num_trucks: int,
        seed: int,
        scenario_name: str,
    ) -> dict[str, Any]:
        rng = random.Random(seed)
        points: list[dict[str, Any]] = []

        for index in range(1, max(1, int(num_points)) + 1):
            anchor = rng.choice(CITY_ANCHORS)
            lat = float(anchor["lat"]) + rng.uniform(-0.0065, 0.0065)
            lng = float(anchor["lng"]) + rng.uniform(-0.0085, 0.0085)
            lat, lng = self._clamp_to_land(lat, lng, city=DEMO_CITY)
            bins = rng.choice([2, 3])
            if bins == 2:
                total_weight = rng.uniform(150.0, 400.0)
            else:
                total_weight = rng.uniform(300.0, 600.0)
            urgency = max(25.0, min(98.0, 30.0 + ((total_weight - 150.0) / 450.0) * 55.0 + rng.uniform(-8.0, 8.0)))
            points.append(
                {
                    "id": f"P{index}",
                    "name": f"{anchor['name']} Point {index}",
                    "lat": round(lat, 6),
                    "lng": round(lng, 6),
                    "number_of_bins": bins,
                    "total_weight_kg": round(total_weight, 2),
                    "demand_kg": round(total_weight, 2),
                    "urgency": round(urgency, 2),
                }
            )

        target_trucks = max(1, int(num_trucks))
        total_weight_kg = sum(float(point["total_weight_kg"]) for point in points)
        default_capacity = max(2200.0, (total_weight_kg / target_trucks) * 1.25)
        trucks = self._build_default_trucks(count=target_trucks, capacity_kg=default_capacity)
        zone_chunk = max(2, len(points) // max(1, target_trucks))
        zones = self._build_zones(points, chunk_size=zone_chunk)
        zone_ids = [zone["id"] for zone in zones]
        for truck in trucks:
            truck["zone_ids"] = zone_ids

        return {
            "city": DEMO_CITY,
            "depot": copy.deepcopy(DEMO_DEPOT),
            "points": points,
            "zones": zones,
            "trucks": trucks,
            "time_slots": copy.deepcopy(DEMO_TIME_SLOTS),
            "objective_weights": {"cost": 0.35, "co2": 0.25, "satisfaction": 0.40},
            "optimization_strategy": "optimized",
            "service_frequency_per_day": 1,
            "active_scenario": scenario_name,
            "dataset_source": "synthetic_generated",
        }

    def _normalize(self, payload: dict[str, Any]) -> dict[str, Any]:
        normalized = copy.deepcopy(payload)
        normalized.setdefault("city", DEMO_CITY)
        normalized.setdefault("depot", copy.deepcopy(DEMO_DEPOT))
        normalized.setdefault("points", [])
        normalized.setdefault("zones", [])
        normalized.setdefault("trucks", [])
        normalized.setdefault("time_slots", copy.deepcopy(DEMO_TIME_SLOTS))
        normalized.setdefault("objective_weights", {"cost": 0.35, "co2": 0.25, "satisfaction": 0.40})
        normalized.setdefault("optimization_strategy", "optimized")
        normalized.setdefault("service_frequency_per_day", 1)
        normalized.setdefault("active_scenario", "demo_baseline")
        normalized.setdefault("dataset_source", "fixed_demo")
        normalized["service_frequency_per_day"] = max(1, int(normalized.get("service_frequency_per_day", 1)))

        depot = normalized["depot"]
        depot["lat"] = float(depot.get("lat", DEMO_DEPOT["lat"]))
        depot["lng"] = float(depot.get("lng", DEMO_DEPOT["lng"]))
        depot["urgency"] = float(depot.get("urgency", 0.0))

        normalized["points"] = [self._sanitize_point(point) for point in normalized.get("points", [])]
        if not normalized["zones"]:
            default_chunk = max(2, len(normalized["points"]) // max(1, len(normalized.get("trucks", [])) or 2))
            normalized["zones"] = self._build_zones(normalized["points"], chunk_size=default_chunk)

        if not normalized["trucks"]:
            normalized["trucks"] = self._build_default_trucks(count=2)

        zone_ids = [zone["id"] for zone in normalized.get("zones", [])]
        for truck in normalized.get("trucks", []):
            truck["capacity_kg"] = float(truck.get("capacity_kg", 0.0))
            truck["speed_mps"] = float(truck.get("speed_mps", 8.0))
            truck["zone_ids"] = truck.get("zone_ids") or zone_ids

        return normalized

    @staticmethod
    def _base_city_name(city: str) -> str:
        return str(city).strip()

    @classmethod
    def _bounds_for_city(cls, city: str) -> dict[str, float]:
        _ = city
        return copy.deepcopy(DEMO_LAND_BOUNDS)

    def _is_on_land(self, lat: float, lng: float, city: str | None = None) -> bool:
        bounds = self._bounds_for_city(city or self._active_city_name())
        return bounds["lat_min"] <= float(lat) <= bounds["lat_max"] and bounds["lng_min"] <= float(lng) <= bounds["lng_max"]

    def _clamp_to_land(self, lat: float, lng: float, city: str | None = None) -> tuple[float, float]:
        bounds = self._bounds_for_city(city or self._active_city_name())
        clamped_lat = min(max(float(lat), bounds["lat_min"]), bounds["lat_max"])
        clamped_lng = min(max(float(lng), bounds["lng_min"]), bounds["lng_max"])
        return clamped_lat, clamped_lng

    def _require_land_coordinate(self, lat: float, lng: float, city: str | None = None) -> tuple[float, float]:
        if not self._is_on_land(lat, lng, city=city):
            city_name = city or self._active_city_name()
            raise ValueError(f"Coordinate ({lat:.5f}, {lng:.5f}) is outside valid urban land area for {city_name}")
        return float(lat), float(lng)

    def ensure_land_coordinate(self, lat: float, lng: float, city: str | None = None) -> tuple[float, float]:
        return self._require_land_coordinate(lat, lng, city=city)

    def _load_from_disk(self) -> dict[str, Any]:
        try:
            payload = json.loads(self.data_file.read_text(encoding="utf-8"))
            return self._normalize(payload)
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            return self._demo_payload(truck_count=2)

    def load(self) -> dict[str, Any]:
        if self._data is None:
            self._data = self._load_from_disk()
            self.persist()
        return copy.deepcopy(self._data) if self._data else {}

    def snapshot(self) -> dict[str, Any]:
        data = self.load()
        city_name = str(data.get("city", DEMO_CITY))
        data["land_bounds"] = self._bounds_for_city(city_name)
        data["predefined_experiments"] = self.predefined_experiments()
        return data

    def persist(self) -> None:
        if self._data is None:
            return
        self.data_file.parent.mkdir(parents=True, exist_ok=True)
        self.data_file.write_text(json.dumps(self._data, ensure_ascii=True, indent=2), encoding="utf-8")

    def available_cities(self) -> list[str]:
        return [DEMO_CITY]

    def predefined_experiments(self) -> list[dict[str, Any]]:
        return copy.deepcopy(PREDEFINED_EXPERIMENTS)

    def _active_city_name(self) -> str:
        if self._data is None:
            self._data = self._load_from_disk()
        return self._base_city_name(str(self._data.get("city", DEMO_CITY)))

    def reset_to_demo_data(self, truck_count: int = 2) -> dict[str, Any]:
        self._data = self._demo_payload(truck_count=max(1, int(truck_count)))
        self.persist()
        return self.snapshot()

    def _next_point_id(self) -> str:
        if self._data is None:
            self._data = self._load_from_disk()
        data_safe = self._data or {}
        point_ids = [point["id"] for point in data_safe.get("points", []) if str(point["id"]).startswith("P")]
        max_num = 0
        for pid in point_ids:
            suffix = str(pid)[1:]
            if suffix.isdigit():
                max_num = max(max_num, int(suffix))
        return f"P{max_num + 1}"

    def _next_truck_id(self) -> str:
        if self._data is None:
            self._data = self._load_from_disk()
        data_safe = self._data or {}
        truck_ids = [truck["id"] for truck in data_safe.get("trucks", []) if str(truck["id"]).startswith("T")]
        max_num = 0
        for tid in truck_ids:
            suffix = str(tid)[1:]
            if suffix.isdigit():
                max_num = max(max_num, int(suffix))
        return f"T{max_num + 1}"

    def _rebuild_zones(self) -> None:
        if self._data is None:
            return
        truck_count = max(1, len(self._data.get("trucks", [])))
        zone_chunk = max(2, len(self._data.get("points", [])) // truck_count)
        zones = self._build_zones(self._data.get("points", []), chunk_size=zone_chunk)
        zone_ids = [zone["id"] for zone in zones]
        self._data["zones"] = zones
        for truck in self._data.get("trucks", []):
            truck["zone_ids"] = zone_ids

    def update_depot(self, lat: float, lng: float, name: str | None = None) -> dict[str, Any]:
        if self._data is None:
            self._data = self._load_from_disk()
        lat, lng = self._require_land_coordinate(lat, lng)
        self._data["depot"]["lat"] = lat
        self._data["depot"]["lng"] = lng
        if name:
            self._data["depot"]["name"] = str(name)
        self.persist()
        return copy.deepcopy(self._data["depot"])

    def set_city(self, city: str) -> dict[str, Any]:
        if self._base_city_name(city) != DEMO_CITY:
            raise ValueError(f"Unsupported city: {city}")
        existing_trucks = len((self._data or {}).get("trucks", []))
        count = existing_trucks if existing_trucks > 0 else 2
        self._data = self._demo_payload(truck_count=count)
        self.persist()
        return self.snapshot()

    def set_optimization_strategy(self, strategy: str) -> str:
        if strategy not in {"optimized", "naive", "balanced", "clarke_wright"}:
            raise ValueError("Invalid strategy")
        if self._data is None:
            self._data = self._load_from_disk()
        self._data["optimization_strategy"] = strategy
        self.persist()
        return strategy

    @staticmethod
    def _sanitize_weights(weights: dict[str, float]) -> dict[str, float]:
        keys = ["cost", "co2", "satisfaction"]
        cleaned = {key: max(0.0, float(weights.get(key, 0.0))) for key in keys}
        total = sum(cleaned.values())
        if total <= 0:
            return {"cost": 0.35, "co2": 0.25, "satisfaction": 0.40}
        return {key: value / total for key, value in cleaned.items()}

    def set_objective_weights(self, weights: dict[str, float]) -> dict[str, float]:
        if self._data is None:
            self._data = self._load_from_disk()
        cleaned = self._sanitize_weights(weights)
        self._data["objective_weights"] = cleaned
        self.persist()
        return cleaned

    def apply_scenario(
        self,
        name: str,
        trucks: int,
        capacity_multiplier: float,
        frequency_per_day: int,
        weights: dict[str, float],
    ) -> dict[str, Any]:
        if self._data is None:
            self._data = self._load_from_disk()

        target_size = max(1, int(trucks))
        cap_multiplier = max(0.5, float(capacity_multiplier))
        service_frequency = max(1, int(frequency_per_day))
        reference_capacity = 3200.0

        self.set_fleet_size(size=target_size, default_capacity_kg=reference_capacity * cap_multiplier)
        normalized_weights = self._sanitize_weights(weights)
        self._data["objective_weights"] = normalized_weights
        self._data["service_frequency_per_day"] = service_frequency
        self._data["active_scenario"] = str(name or "scenario")
        self.persist()
        return {
            "name": self._data["active_scenario"],
            "trucks": target_size,
            "capacity_multiplier": cap_multiplier,
            "frequency_per_day": service_frequency,
            "weights": normalized_weights,
        }

    def apply_predefined_experiment(self, test_id: str) -> dict[str, Any]:
        config = PREDEFINED_EXPERIMENTS_MAP.get(test_id)
        if config is None:
            raise ValueError(f"Unknown experiment id: {test_id}")

        payload = self._build_generated_dataset(
            num_points=int(config["points"]),
            num_trucks=int(config["trucks"]),
            seed=int(config["seed"]),
            scenario_name=str(config["label"]),
        )
        self._data = self._normalize(payload)
        self.persist()
        return copy.deepcopy(config)

    def add_pickup_point(
        self,
        lat: float,
        lng: float,
        demand_kg: float,
        urgency: float,
        zone_id: str | None = None,
        name: str | None = None,
    ) -> dict[str, Any]:
        if self._data is None:
            self._data = self._load_from_disk()
        lat, lng = self._require_land_coordinate(lat, lng)
        point_id = self._next_point_id()
        total_weight = max(150.0, min(600.0, float(demand_kg)))
        bins = 2 if total_weight <= 400.0 else 3
        point = {
            "id": point_id,
            "name": str(name or f"Pickup {point_id}"),
            "lat": lat,
            "lng": lng,
            "number_of_bins": bins,
            "total_weight_kg": round(total_weight, 2),
            "demand_kg": round(total_weight, 2),
            "urgency": round(max(0.0, min(100.0, float(urgency))), 2),
        }
        self._data["points"].append(point)
        self._rebuild_zones()

        if zone_id:
            target = next((zone for zone in self._data["zones"] if zone["id"] == zone_id), None)
            if target and point_id not in target["point_ids"]:
                target["point_ids"].append(point_id)
                target["expected_load_kg"] = round(
                    sum(float(p["demand_kg"]) for p in self._data["points"] if p["id"] in target["point_ids"]),
                    2,
                )

        self.persist()
        return copy.deepcopy(point)

    def add_truck(self, capacity_kg: float, speed_mps: float = 8.0, zone_ids: list[str] | None = None) -> dict[str, Any]:
        if self._data is None:
            self._data = self._load_from_disk()
        zones = [zone["id"] for zone in self._data.get("zones", [])]
        truck = {
            "id": self._next_truck_id(),
            "capacity_kg": float(max(1000.0, capacity_kg)),
            "zone_ids": zone_ids or zones,
            "speed_mps": float(max(1.0, speed_mps)),
        }
        self._data["trucks"].append(truck)
        self.persist()
        return copy.deepcopy(truck)

    def remove_truck(self, truck_id: str) -> bool:
        if self._data is None:
            self._data = self._load_from_disk()
        if len(self._data.get("trucks", [])) <= 1:
            return False
        previous = len(self._data["trucks"])
        self._data["trucks"] = [truck for truck in self._data["trucks"] if truck["id"] != truck_id]
        if len(self._data["trucks"]) == previous:
            return False
        self.persist()
        return True

    def update_truck_capacity(self, truck_id: str, capacity_kg: float) -> dict[str, Any] | None:
        if self._data is None:
            self._data = self._load_from_disk()
        for truck in self._data.get("trucks", []):
            if truck["id"] == truck_id:
                truck["capacity_kg"] = float(max(1000.0, capacity_kg))
                self.persist()
                return copy.deepcopy(truck)
        return None

    def set_fleet_size(self, size: int, default_capacity_kg: float = 3200.0) -> list[dict[str, Any]]:
        if self._data is None:
            self._data = self._load_from_disk()
        target_size = max(1, int(size))
        trucks = self._data.get("trucks", [])
        zones = [zone["id"] for zone in self._data.get("zones", [])]

        while len(trucks) < target_size:
            trucks.append(
                {
                    "id": self._next_truck_id(),
                    "capacity_kg": float(max(1000.0, default_capacity_kg)),
                    "zone_ids": zones,
                    "speed_mps": 8.0,
                }
            )
        while len(trucks) > target_size:
            trucks.pop()

        self._data["trucks"] = trucks
        self.persist()
        return copy.deepcopy(trucks)

    def generate_stress_dataset(self, num_points: int, num_trucks: int, seed: int = 42) -> dict[str, Any]:
        payload = self._build_generated_dataset(
            num_points=max(1, int(num_points)),
            num_trucks=max(1, int(num_trucks)),
            seed=int(seed),
            scenario_name=f"Generated {num_points}p-{num_trucks}t",
        )
        self._data = self._normalize(payload)
        self.persist()

        points = self._data.get("points", [])
        bins_distribution = {
            "2_bins": sum(1 for point in points if int(point.get("number_of_bins", 2)) == 2),
            "3_bins": sum(1 for point in points if int(point.get("number_of_bins", 2)) == 3),
        }
        weights = [float(point.get("total_weight_kg", 0.0)) for point in points]
        return {
            "num_points": len(points),
            "num_trucks": len(self._data.get("trucks", [])),
            "total_weight_kg": round(sum(weights), 2),
            "min_weight_kg": round(min(weights), 2) if weights else 0.0,
            "max_weight_kg": round(max(weights), 2) if weights else 0.0,
            "bins_distribution": bins_distribution,
            "seed": int(seed),
        }

    def snap_nodes_to_roads(
        self,
        snap_fn: Callable[[float, float], tuple[float, float]],
        max_points: int | None = None,
    ) -> dict[str, int]:
        if self._data is None:
            self._data = self._load_from_disk()

        depot = self._data.get("depot", {})
        depot_lat, depot_lng = snap_fn(float(depot["lat"]), float(depot["lng"]))
        self._data["depot"]["lat"] = depot_lat
        self._data["depot"]["lng"] = depot_lng

        snapped_points = 0
        points = self._data.get("points", [])
        limit = len(points) if max_points is None else max(0, min(len(points), int(max_points)))
        for idx, point in enumerate(points):
            if idx >= limit:
                break
            lat, lng = snap_fn(float(point["lat"]), float(point["lng"]))
            point["lat"] = lat
            point["lng"] = lng
            snapped_points += 1

        self.persist()
        return {"snapped_depot": 1, "snapped_points": snapped_points}
