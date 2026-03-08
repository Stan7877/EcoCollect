from __future__ import annotations

from backend.services.data_service import DataService
from backend.utils.geo import build_distance_matrix, dijkstra_distances, floyd_warshall


class Level1Service:
    def __init__(self, data_service: DataService | None = None) -> None:
        self.data_service = data_service or DataService()

    def run(self) -> dict:
        data = self.data_service.load()
        nodes = [data["depot"], *data["points"]]
        matrix = build_distance_matrix(nodes)
        dijkstra_from_depot = dijkstra_distances(matrix, source=0) if matrix else []
        floyd_scope_size = min(len(nodes), 120)
        floyd_nodes = nodes[:floyd_scope_size]
        floyd_input = [row[:floyd_scope_size] for row in matrix[:floyd_scope_size]]
        floyd_matrix = floyd_warshall(floyd_input) if floyd_input else []
        edges: list[dict] = []

        for i in range(len(nodes)):
            for j in range(i + 1, len(nodes)):
                edges.append(
                    {
                        "from": nodes[i]["id"],
                        "to": nodes[j]["id"],
                        "distance_m": round(matrix[i][j], 2),
                    }
                )

        return {
            "city": data.get("city", "unknown"),
            "nodes": nodes,
            "distance_matrix_m": [[round(v, 2) for v in row] for row in matrix],
            "graph_edges": edges,
            "shortest_paths": {
                "dijkstra_from_depot_m": [
                    {"node_id": node["id"], "distance_m": round(dijkstra_from_depot[idx], 2)}
                    for idx, node in enumerate(nodes)
                ],
                "floyd_warshall_scope_nodes": [node["id"] for node in floyd_nodes],
                "floyd_warshall_distance_matrix_m": [[round(v, 2) for v in row] for row in floyd_matrix],
            },
            "algorithms": ["haversine", "dijkstra", "floyd_warshall"],
        }
