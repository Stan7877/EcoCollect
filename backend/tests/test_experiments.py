from __future__ import annotations


def test_predefined_experiments_list(client):
    response = client.get("/api/experiments/predefined")
    payload = response.get_json()
    assert response.status_code == 200
    experiments = payload["experiments"]
    assert len(experiments) == 3
    assert {(item["trucks"], item["points"]) for item in experiments} == {(5, 50), (10, 100), (20, 500)}


def test_run_predefined_experiment_builds_required_dataset(client):
    response = client.post("/api/experiments/run", json={"test_id": "test1"})
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["operation"] == "experiment_run_predefined"

    dataset = payload["snapshot"]["dataset"]
    assert len(dataset["trucks"]) == 5
    assert len(dataset["points"]) == 50

    for point in dataset["points"]:
        assert point["number_of_bins"] in (2, 3)
        assert 150.0 <= point["total_weight_kg"] <= 600.0
        assert point["demand_kg"] == point["total_weight_kg"]


def test_run_all_required_experiments(client):
    response = client.post("/api/experiments/run-all", json={})
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["operation"] == "experiments_run_all"
    assert payload["summary"]["tests_run"] == 3
    assert len(payload["results"]) == 3


def test_level1_exposes_dijkstra_and_floyd(client):
    response = client.get("/api/niveau1")
    payload = response.get_json()
    assert response.status_code == 200
    assert "dijkstra" in payload["algorithms"]
    assert "floyd_warshall" in payload["algorithms"]
    assert "shortest_paths" in payload
