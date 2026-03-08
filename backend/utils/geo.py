from __future__ import annotations

import math
from typing import Iterable

EARTH_RADIUS_M = 6371000


def haversine_distance_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lng2 - lng1)

    a = math.sin(delta_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return EARTH_RADIUS_M * c


def build_distance_matrix(points: Iterable[dict[str, float]]) -> list[list[float]]:
    pts = list(points)
    matrix: list[list[float]] = []
    for i, p1 in enumerate(pts):
        row: list[float] = []
        for j, p2 in enumerate(pts):
            if i == j:
                row.append(0.0)
            else:
                row.append(haversine_distance_m(p1["lat"], p1["lng"], p2["lat"], p2["lng"]))
        matrix.append(row)
    return matrix


def dijkstra_distances(matrix: list[list[float]], source: int) -> list[float]:
    size = len(matrix)
    distances = [math.inf] * size
    visited = [False] * size
    distances[source] = 0.0

    for _ in range(size):
        current = -1
        current_distance = math.inf
        for idx in range(size):
            if not visited[idx] and distances[idx] < current_distance:
                current = idx
                current_distance = distances[idx]
        if current < 0:
            break

        visited[current] = True
        for neighbor in range(size):
            if visited[neighbor]:
                continue
            weight = matrix[current][neighbor]
            if current_distance + weight < distances[neighbor]:
                distances[neighbor] = current_distance + weight

    return distances


def floyd_warshall(matrix: list[list[float]]) -> list[list[float]]:
    size = len(matrix)
    dist = [row[:] for row in matrix]
    for k in range(size):
        dist_k = dist[k]
        for i in range(size):
            ik = dist[i][k]
            if ik == math.inf:
                continue
            row_i = dist[i]
            for j in range(size):
                alt = ik + dist_k[j]
                if alt < row_i[j]:
                    row_i[j] = alt
    return dist
