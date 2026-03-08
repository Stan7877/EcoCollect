from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request

from backend.utils.safe_json import sanitize_json_value

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _pipeline():
    return current_app.config["pipeline"]


def _safe_response(payload: dict, status_code: int = 200):
    return jsonify(sanitize_json_value(payload)), status_code


def _require_float(payload: dict, key: str) -> float:
    if key not in payload:
        raise ValueError(f"Missing field: {key}")
    return float(payload[key])


@api_bp.get("/niveau1")
def get_niveau1():
    return _safe_response(_pipeline().state.niveau1 or {"error": "Niveau 1 unavailable"}, 200)


@api_bp.get("/niveau2")
def get_niveau2():
    return _safe_response(_pipeline().state.niveau2 or {"error": "Niveau 2 unavailable"}, 200)


@api_bp.get("/niveau3")
def get_niveau3():
    return _safe_response(_pipeline().state.niveau3 or {"error": "Niveau 3 unavailable"}, 200)


@api_bp.get("/niveau4")
def get_niveau4():
    return _safe_response(_pipeline().state.niveau4 or {"error": "Niveau 4 unavailable"}, 200)


@api_bp.get("/niveau5")
def get_niveau5():
    return _safe_response(_pipeline().state.niveau5 or {"error": "Niveau 5 unavailable"}, 200)


@api_bp.post("/simulation/start")
def start_simulation():
    payload = request.get_json(silent=True) or {}
    speed = int(payload.get("speed_multiplier", 1))
    state = _pipeline().simulation.start(speed_multiplier=max(1, speed))
    return _safe_response({"status": "started", "simulation": state}, 200)


@api_bp.post("/simulation/stop")
def stop_simulation():
    state = _pipeline().simulation.stop()
    return _safe_response({"status": "stopped", "simulation": state}, 200)


@api_bp.get("/simulation/status")
def simulation_status():
    return _safe_response(_pipeline().simulation.status(), 200)


@api_bp.post("/simulation/tick")
def simulation_tick():
    payload = request.get_json(silent=True) or {}
    dt_seconds = float(payload.get("dt_seconds", 1.0))
    state = _pipeline().simulation.tick(max(dt_seconds, 0.0))
    return _safe_response({"status": "ok", "simulation": state}, 200)


@api_bp.post("/simulation/inject")
def simulation_inject():
    payload = request.get_json(silent=True) or {}
    event_type = str(payload.get("event_type", "custom"))
    severity = str(payload.get("severity", "medium"))
    detail = str(payload.get("detail", ""))
    event = _pipeline().simulation.inject_event(event_type=event_type, severity=severity, detail=detail)
    return _safe_response({"status": "injected", "event": event, "simulation": _pipeline().simulation.status()}, 200)


@api_bp.post("/simulation/reoptimize")
def simulation_reoptimize():
    result = _pipeline().simulation.trigger_reoptimization()
    _pipeline().run_all()
    return _safe_response({"status": "triggered", **result, "snapshot": _pipeline().snapshot()}, 200)


@api_bp.get("/status")
def get_status():
    return _safe_response(_pipeline().status(), 200)


@api_bp.get("/state")
def get_state():
    return _safe_response({"dataset": _pipeline().get_dataset()}, 200)


@api_bp.get("/snapshot")
def get_snapshot():
    return _safe_response({"snapshot": _pipeline().snapshot()}, 200)


@api_bp.post("/operations/depot/relocate")
def relocate_depot():
    payload = request.get_json(silent=True) or {}
    try:
        lat = _require_float(payload, "lat")
        lng = _require_float(payload, "lng")
        name = payload.get("name")
        result = _pipeline().relocate_depot(lat=lat, lng=lng, name=name)
        return _safe_response({"operation": "depot_relocation", **result, "snapshot": _pipeline().snapshot()}, 200)
    except (TypeError, ValueError) as exc:
        return _safe_response({"error": str(exc)}, 400)


@api_bp.post("/operations/pickups/add")
def add_pickup():
    payload = request.get_json(silent=True) or {}
    try:
        lat = _require_float(payload, "lat")
        lng = _require_float(payload, "lng")
        demand_kg = float(payload.get("demand_kg", 450.0))
        urgency = float(payload.get("urgency", 75.0))
        zone_id = payload.get("zone_id")
        result = _pipeline().add_pickup(lat=lat, lng=lng, demand_kg=demand_kg, urgency=urgency, zone_id=zone_id)
        return _safe_response({"operation": "pickup_add", **result, "snapshot": _pipeline().snapshot()}, 200)
    except (TypeError, ValueError) as exc:
        return _safe_response({"error": str(exc)}, 400)


@api_bp.post("/operations/trucks/add")
def add_truck():
    payload = request.get_json(silent=True) or {}
    capacity_kg = float(payload.get("capacity_kg", 2800.0))
    speed_mps = float(payload.get("speed_mps", 8.0))
    result = _pipeline().add_truck(capacity_kg=capacity_kg, speed_mps=speed_mps)
    return _safe_response({"operation": "truck_add", **result, "snapshot": _pipeline().snapshot()}, 200)


@api_bp.post("/operations/trucks/remove")
def remove_truck():
    payload = request.get_json(silent=True) or {}
    truck_id = str(payload.get("truck_id", ""))
    result = _pipeline().remove_truck(truck_id=truck_id)
    return _safe_response({"operation": "truck_remove", **result, "snapshot": _pipeline().snapshot()}, 200)


@api_bp.post("/operations/trucks/capacity")
def update_truck_capacity():
    payload = request.get_json(silent=True) or {}
    truck_id = str(payload.get("truck_id", ""))
    capacity_kg = float(payload.get("capacity_kg", 2800.0))
    result = _pipeline().update_truck_capacity(truck_id=truck_id, capacity_kg=capacity_kg)
    return _safe_response({"operation": "truck_capacity_update", **result, "snapshot": _pipeline().snapshot()}, 200)


@api_bp.post("/operations/fleet/size")
def set_fleet_size():
    payload = request.get_json(silent=True) or {}
    try:
        size = int(payload.get("size", 1))
        default_capacity_kg = float(payload.get("default_capacity_kg", 2800.0))
        result = _pipeline().set_fleet_size(size=size, default_capacity_kg=default_capacity_kg)
        return _safe_response({"operation": "fleet_size_update", **result, "snapshot": _pipeline().snapshot()}, 200)
    except (TypeError, ValueError) as exc:
        return _safe_response({"error": str(exc)}, 400)


@api_bp.post("/operations/city/select")
def select_city():
    payload = request.get_json(silent=True) or {}
    city = str(payload.get("city", ""))
    try:
        result = _pipeline().set_city(city)
        return _safe_response({"operation": "city_select", **result, "snapshot": _pipeline().snapshot()}, 200)
    except ValueError as exc:
        return _safe_response({"error": str(exc)}, 400)


@api_bp.post("/operations/strategy/set")
def set_strategy():
    payload = request.get_json(silent=True) or {}
    strategy = str(payload.get("strategy", "optimized"))
    try:
        result = _pipeline().set_optimization_strategy(strategy)
        return _safe_response({"operation": "strategy_set", **result, "snapshot": _pipeline().snapshot()}, 200)
    except ValueError as exc:
        return _safe_response({"error": str(exc)}, 400)


@api_bp.post("/operations/objectives/set")
def set_objectives():
    payload = request.get_json(silent=True) or {}
    weights = payload.get("weights", {})
    if not isinstance(weights, dict):
        return _safe_response({"error": "weights must be an object"}, 400)
    result = _pipeline().set_objective_weights(weights)
    return _safe_response({"operation": "objectives_set", **result, "snapshot": _pipeline().snapshot()}, 200)


@api_bp.post("/operations/scenario/apply")
def apply_scenario():
    payload = request.get_json(silent=True) or {}
    try:
        name = str(payload.get("name", "Scenario"))
        trucks = int(payload.get("trucks", 3))
        capacity_multiplier = float(payload.get("capacity_multiplier", 1.0))
        frequency_per_day = int(payload.get("frequency_per_day", 1))
        weights = payload.get("weights", {})
        if not isinstance(weights, dict):
            return _safe_response({"error": "weights must be an object"}, 400)
        result = _pipeline().apply_scenario(
            name=name,
            trucks=trucks,
            capacity_multiplier=capacity_multiplier,
            frequency_per_day=frequency_per_day,
            weights=weights,
        )
        return _safe_response({"operation": "scenario_apply", **result, "snapshot": _pipeline().snapshot()}, 200)
    except (TypeError, ValueError) as exc:
        return _safe_response({"error": str(exc)}, 400)


@api_bp.post("/stress/run")
def stress_run():
    payload = request.get_json(silent=True) or {}
    try:
        num_points = int(payload.get("num_points", 100))
        num_trucks = int(payload.get("num_trucks", 20))
        seed = int(payload.get("seed", 42))
    except (TypeError, ValueError) as exc:
        return _safe_response({"error": str(exc)}, 400)
    result = _pipeline().run_generated_experiment(num_points=num_points, num_trucks=num_trucks, seed=seed)
    return _safe_response({"operation": "stress_run", **result, "snapshot": _pipeline().snapshot()}, 200)


@api_bp.get("/experiments/predefined")
def predefined_experiments():
    return _safe_response({"experiments": _pipeline().data_service.predefined_experiments()}, 200)


@api_bp.post("/experiments/run")
def run_experiment():
    payload = request.get_json(silent=True) or {}
    test_id = payload.get("test_id")
    try:
        if test_id:
            result = _pipeline().run_predefined_experiment(test_id=str(test_id))
            return _safe_response({"operation": "experiment_run_predefined", **result, "snapshot": _pipeline().snapshot()}, 200)

        num_points = int(payload.get("num_points", 50))
        num_trucks = int(payload.get("num_trucks", 5))
        seed = int(payload.get("seed", 42))
        result = _pipeline().run_generated_experiment(num_points=num_points, num_trucks=num_trucks, seed=seed)
        return _safe_response({"operation": "experiment_run_custom", **result, "snapshot": _pipeline().snapshot()}, 200)
    except (TypeError, ValueError) as exc:
        return _safe_response({"error": str(exc)}, 400)


@api_bp.post("/experiments/run-all")
def run_all_required_experiments():
    result = _pipeline().run_required_experiments()
    return _safe_response({"operation": "experiments_run_all", **result, "snapshot": _pipeline().snapshot()}, 200)
