from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

from backend.services.data_service import DataService
from backend.services.level4_service import Level4Service


@dataclass
class DynamicState:
    tick: int
    fill_levels: dict[str, float]
    urgent_points: list[str]
    events: list[dict]
    reoptimized: bool


class Level5Service:
    def __init__(self, data_service: DataService | None = None, level4_service: Level4Service | None = None) -> None:
        self.data_service = data_service or DataService()
        self.level4_service = level4_service or Level4Service(self.data_service)
        self.random = random.Random(42)

    def _simulate_tick(self, fill_levels: dict[str, float], points: list[dict], tick: int) -> DynamicState:
        events = []
        for point in points:
            growth = self.random.uniform(2.0, 10.0)
            fill_levels[point["id"]] = min(100.0, fill_levels[point["id"]] + growth)

        urgent = [pid for pid, val in fill_levels.items() if val >= 90.0]

        if tick % 2 == 0:
            events.append({"type": "traffic", "severity": "medium", "detail": "Road congestion detected"})
        if tick % 3 == 0:
            events.append({"type": "breakdown", "severity": "high", "detail": "Truck incident reported"})

        reoptimized = bool(urgent or events)
        return DynamicState(tick=tick, fill_levels=dict(fill_levels), urgent_points=urgent, events=events, reoptimized=reoptimized)

    @staticmethod
    def _multi_objective_score(cost: float, co2: float, satisfaction: float, equity: float, weights: dict[str, float]) -> float:
        # Lower is better; satisfaction/equity are converted to penalties.
        cost_w = float(weights.get("cost", 0.35))
        co2_w = float(weights.get("co2", 0.25))
        sat_w = float(weights.get("satisfaction", 0.40))
        sat_penalty_w = sat_w * 0.5
        equity_penalty_w = sat_w * 0.5
        return cost_w * cost + co2_w * co2 + sat_penalty_w * (100.0 - satisfaction) + equity_penalty_w * (100.0 - equity)

    def run(self, level4_result: dict | None = None) -> dict:
        data = self.data_service.load()
        lvl4 = level4_result or self.level4_service.run()
        objective_weights = data.get("objective_weights", {"cost": 0.35, "co2": 0.25, "satisfaction": 0.40})

        fill_levels = {p["id"]: p.get("urgency", 20.0) for p in data["points"]}
        timeline: list[dict[str, Any]] = []

        for tick in range(1, 6):
            state = self._simulate_tick(fill_levels, data["points"], tick)
            timeline.append(
                {
                    "tick": state.tick,
                    "fill_levels": {k: round(v, 2) for k, v in state.fill_levels.items()},
                    "urgent_points": state.urgent_points,
                    "events": state.events,
                    "reoptimization_triggered": state.reoptimized,
                }
            )

        route_dist_km = lvl4["performance"]["total_road_distance_m"] / 1000.0
        cost = route_dist_km * 1.8
        co2 = route_dist_km * 0.85
        urgent_count = len(timeline[-1]["urgent_points"])
        satisfaction = max(55.0, 100.0 - urgent_count * 4.0)

        utilizations = [r["load_kg"] / r["capacity_kg"] for r in lvl4["routes"] if r["capacity_kg"] > 0]
        if utilizations:
            mean_u = sum(utilizations) / len(utilizations)
            variance = sum((u - mean_u) ** 2 for u in utilizations) / len(utilizations)
            equity = max(0.0, 100.0 - (variance ** 0.5) * 100.0)
        else:
            equity = 100.0

        score = self._multi_objective_score(cost, co2, satisfaction, equity, objective_weights)

        return {
            "dynamic_timeline": timeline,
            "objectives": {
                "cost": round(cost, 2),
                "co2": round(co2, 2),
                "satisfaction": round(satisfaction, 2),
                "equity": round(equity, 2),
            },
            "objective_weights": objective_weights,
            "multi_objective_score": round(score, 2),
            "reoptimizations": sum(1 for item in timeline if item["reoptimization_triggered"]),
        }
