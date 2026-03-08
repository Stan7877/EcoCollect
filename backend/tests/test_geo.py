from __future__ import annotations

from backend.utils.geo import haversine_distance_m


def test_haversine_distance_positive():
    d = haversine_distance_m(33.589886, -7.603869, 33.581624, -7.633445)
    assert d > 0
    assert d < 10000
