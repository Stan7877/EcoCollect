from __future__ import annotations


def test_niveau_endpoints(client):
    for endpoint in ["/api/niveau1", "/api/niveau2", "/api/niveau3", "/api/niveau4", "/api/niveau5"]:
        response = client.get(endpoint)
        assert response.status_code == 200
        assert response.is_json


def test_status_endpoint(client):
    response = client.get("/api/status")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["initialized"] is True
    assert set(payload["levels"].keys()) == {"niveau1", "niveau2", "niveau3", "niveau4", "niveau5"}


def test_snapshot_endpoint(client):
    response = client.get("/api/snapshot")
    payload = response.get_json()
    assert response.status_code == 200
    assert "snapshot" in payload
    assert "dataset" in payload["snapshot"]
    assert "levels" in payload["snapshot"]
    assert "meta" in payload["snapshot"]


def test_depot_relocation_triggers_snapshot(client):
    state = client.get("/api/state").get_json()
    depot = state["dataset"]["depot"]
    response = client.post("/api/operations/depot/relocate", json={"lat": depot["lat"], "lng": depot["lng"]})
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["operation"] == "depot_relocation"
    assert "snapshot" in payload
    assert payload["snapshot"]["levels"]["niveau4"] is not None


def test_strategy_update(client):
    response = client.post("/api/operations/strategy/set", json={"strategy": "balanced"})
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["snapshot"]["dataset"]["optimization_strategy"] == "balanced"


def test_apply_scenario_updates_backend_state(client):
    response = client.post(
        "/api/operations/scenario/apply",
        json={
            "name": "Peak Hours",
            "trucks": 5,
            "capacity_multiplier": 1.2,
            "frequency_per_day": 2,
            "weights": {"cost": 0.3, "co2": 0.4, "satisfaction": 0.3},
        },
    )
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["operation"] == "scenario_apply"
    dataset = payload["snapshot"]["dataset"]
    assert dataset["active_scenario"] == "Peak Hours"
    assert len(dataset["trucks"]) == 5
    assert dataset["service_frequency_per_day"] == 2


def test_pickup_outside_land_area_rejected(client):
    response = client.post("/api/operations/pickups/add", json={"lat": 33.55, "lng": -8.2, "demand_kg": 300, "urgency": 70})
    payload = response.get_json()
    assert response.status_code == 400
    assert "outside valid urban land area" in payload["error"]
