from __future__ import annotations

import json

from backend.routing.routing_service import RoutingService


class DummyResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


def test_routing_cache(monkeypatch, tmp_path):
    calls = {"count": 0}

    def fake_get(*args, **kwargs):  # pylint: disable=unused-argument
        calls["count"] += 1
        return DummyResponse(
            {
                "routes": [
                    {
                        "distance": 1234.0,
                        "duration": 456.0,
                        "geometry": "_p~iF~ps|U_ulLnnqC_mqNvxq`@",
                        "legs": [],
                    }
                ]
            }
        )

    monkeypatch.setattr("requests.get", fake_get)
    cache_path = tmp_path / "osrm_cache.json"
    service = RoutingService(cache_file=cache_path)

    points = [{"lat": 33.5, "lng": -7.6}, {"lat": 33.6, "lng": -7.5}]
    first = service.route(points)
    second = service.route(points)

    assert first["distance_m"] == 1234.0
    assert second["duration_s"] == 456.0
    assert first["geometry"]["type"] == "LineString"
    assert len(first["geometry"]["coordinates"]) == 3
    assert first["geometry_encoded"] == "_p~iF~ps|U_ulLnnqC_mqNvxq`@"
    assert calls["count"] == 1

    persisted = json.loads(cache_path.read_text(encoding="utf-8"))
    assert len(persisted.keys()) == 1
