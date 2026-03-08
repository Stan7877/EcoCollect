from __future__ import annotations

from backend.routing.routing_service import RoutingError
from backend.services.level4_service import Level4Service


def test_level4_performance_flag(monkeypatch):
    from backend.routing import routing_service

    def fake_route(self, ordered_points):  # pylint: disable=unused-argument
        return {
            "distance_m": 9000.0,
            "duration_s": 1800.0,
            "geometry": {
                "type": "LineString",
                "coordinates": [[p["lng"], p["lat"]] for p in ordered_points],
            },
            "legs": [],
        }

    monkeypatch.setattr(routing_service.RoutingService, "route", fake_route)
    payload = Level4Service().run()

    assert "routes" in payload
    assert "performance" in payload
    assert "target_improvement_15pct_met" in payload["performance"]


def test_level4_does_not_fallback_to_straight_line_when_routing_fails(monkeypatch):
    from backend.routing import routing_service

    def fake_route(self, ordered_points):  # pylint: disable=unused-argument
        raise RoutingError("forced failure")

    monkeypatch.setattr(routing_service.RoutingService, "route", fake_route)
    payload = Level4Service().run()

    assert payload["routes"]
    for route in payload["routes"]:
        assert route["routing_success"] is False
        assert route["optimized_geometry"]["coordinates"] == []
        assert route["naive_geometry"]["coordinates"] == []
