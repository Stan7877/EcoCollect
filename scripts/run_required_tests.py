from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.routing.routing_service import RoutingService
from backend.services.pipeline_service import PipelineService


def _enable_offline_routing() -> None:
    def fake_route(self, ordered_points):  # pylint: disable=unused-argument
        coords = [[float(point["lng"]), float(point["lat"])] for point in ordered_points]
        distance_m = 0.0
        for idx in range(len(ordered_points) - 1):
            a = ordered_points[idx]
            b = ordered_points[idx + 1]
            d_lat = float(a["lat"]) - float(b["lat"])
            d_lng = float(a["lng"]) - float(b["lng"])
            distance_m += ((d_lat**2 + d_lng**2) ** 0.5) * 111_000.0
        return {
            "distance_m": float(distance_m),
            "duration_s": float(distance_m / 8.0) if distance_m > 0 else 0.0,
            "geometry": {"type": "LineString", "coordinates": coords},
            "legs": [],
        }

    def fake_nearest(self, lat, lng):  # pylint: disable=unused-argument
        return {"lat": float(lat), "lng": float(lng), "distance_m": 0.0}

    RoutingService.route = fake_route  # type: ignore[method-assign]
    RoutingService.nearest = fake_nearest  # type: ignore[method-assign]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run required EcoCollect experiments.")
    parser.add_argument("--online", action="store_true", help="Use live OSRM routing (slower, requires network).")
    args = parser.parse_args()

    if not args.online:
        _enable_offline_routing()

    pipeline = PipelineService()
    report = pipeline.run_required_experiments()
    results = report.get("results", [])

    print("EcoCollect Required Tests")
    print(f"Routing mode: {'online_osrm' if args.online else 'offline_fast'}")
    print("=" * 72)
    print(f"{'Test':<10} {'Points':>8} {'Trucks':>8} {'Distance(km)':>14} {'Waste(kg)':>12} {'Eff.(ton/km)':>14} {'Runtime(ms)':>12}")
    for run in results:
        label = run.get("experiment", {}).get("label", "Run")
        setup = run.get("setup", {})
        vrp = run.get("vrp", {})
        perf = run.get("performance", {})
        print(
            f"{label:<10} "
            f"{int(setup.get('num_points', 0)):>8} "
            f"{int(setup.get('num_trucks', 0)):>8} "
            f"{float(vrp.get('total_road_distance_km', 0.0)):>14.3f} "
            f"{float(vrp.get('total_waste_kg', 0.0)):>12.2f} "
            f"{float(vrp.get('average_efficiency_ton_per_km', 0.0)):>14.4f} "
            f"{float(perf.get('total_ms', 0.0)):>12.2f}"
        )
        
        # Display individual truck metrics
        truck_metrics = perf.get("per_truck_metrics", [])
        if truck_metrics:
            print(f"  └─ Truck Breakdown for {label}:")
            for tm in truck_metrics:
                t_id = tm.get("truck_id", "Unknown")
                t_dist = float(tm.get("distance_km", 0.0))
                t_waste = float(tm.get("waste_collected_kg", 0.0))
                t_eff = float(tm.get("tonnage_per_km", 0.0))
                print(f"     -> {t_id:<5} | Dist: {t_dist:>7.3f} km | Waste: {t_waste:>7.2f} kg | Eff: {t_eff:>7.4f} ton/km")
        print("-" * 72)
    print("=" * 72)
    print(f"Total batch runtime: {float(report.get('summary', {}).get('total_runtime_ms', 0.0)):.2f} ms")

    output_file = Path("output") / "required_experiments_results.json"
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(json.dumps(report, ensure_ascii=True, indent=2), encoding="utf-8")
    print(f"Saved: {output_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
