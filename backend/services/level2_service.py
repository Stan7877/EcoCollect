from __future__ import annotations

from backend.services.data_service import DataService


class Level2Service:
    def __init__(self, data_service: DataService | None = None) -> None:
        self.data_service = data_service or DataService()

    @staticmethod
    def _assign_points(points: list[dict], trucks: list[dict]) -> dict[str, list[str]]:
        if not trucks:
            return {}
        loads = {truck["id"]: 0.0 for truck in trucks}
        mapping: dict[str, list[str]] = {truck["id"]: [] for truck in trucks}
        ordered_points = sorted(points, key=lambda point: float(point.get("demand_kg", 0.0)), reverse=True)

        for point in ordered_points:
            target_truck = min(trucks, key=lambda truck: loads[truck["id"]])
            tid = target_truck["id"]
            mapping[tid].append(point["id"])
            loads[tid] += float(point.get("demand_kg", 0.0))
        return mapping

    def run(self) -> dict:
        data = self.data_service.load()
        points = data.get("points", [])
        trucks = data.get("trucks", [])

        point_by_id = {point["id"]: point for point in points}
        point_split = self._assign_points(points=points, trucks=trucks)

        zone_loads: dict[str, float] = {}
        assignments: list[dict] = []
        overloaded_trucks: list[str] = []

        for idx, truck in enumerate(trucks):
            truck_id = truck["id"]
            assigned_point_ids = point_split.get(truck_id, [])
            zone_id = f"SPLIT_{idx + 1}"
            load_kg = float(sum(float(point_by_id[pid]["demand_kg"]) for pid in assigned_point_ids))
            capacity = float(truck.get("capacity_kg", 0.0))
            utilization = round((load_kg / capacity) * 100.0, 2) if capacity > 0 else 0.0
            if capacity > 0 and load_kg > capacity:
                overloaded_trucks.append(truck_id)

            zone_loads[zone_id] = round(load_kg, 2)
            assignments.append(
                {
                    "truck_id": truck_id,
                    "zone_ids": [zone_id] if assigned_point_ids else [],
                    "point_ids": assigned_point_ids,
                    "load_kg": round(load_kg, 2),
                    "capacity_kg": round(capacity, 2),
                    "utilization_pct": utilization,
                }
            )

        return {
            "assignments": assignments,
            "unassigned_zones": [],
            "zone_loads_kg": zone_loads,
            "constraints": {
                "capacity_respected": len(overloaded_trucks) == 0,
                "zone_access_respected": True,
            },
            "strategy": "balanced_greedy",
            "overloaded_trucks": overloaded_trucks,
        }
