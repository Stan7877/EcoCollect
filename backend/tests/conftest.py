from __future__ import annotations

import pytest

from backend.app import create_app


@pytest.fixture
def client(monkeypatch):
    from backend.routing import routing_service

    def fake_route(self, ordered_points):  # pylint: disable=unused-argument
        coords = [[p["lng"], p["lat"]] for p in ordered_points]
        return {
            "distance_m": 12000.0,
            "duration_s": 2400.0,
            "geometry": {"type": "LineString", "coordinates": coords},
            "legs": [],
        }

    def fake_nearest(self, lat, lng):  # pylint: disable=unused-argument
        return {"lat": float(lat), "lng": float(lng), "distance_m": 0.0}

    monkeypatch.setattr(routing_service.RoutingService, "route", fake_route)
    monkeypatch.setattr(routing_service.RoutingService, "nearest", fake_nearest)
    app = create_app()
    app.config.update({"TESTING": True})
    with app.test_client() as test_client:
        yield test_client
