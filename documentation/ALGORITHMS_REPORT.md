# EcoCollect Algorithm Report

## 1. Problem Setting
EcoCollect solves a city-scale waste collection planning problem where:
- a depot dispatches trucks,
- each collection point has `latitude`, `longitude`, `number_of_bins` (2 or 3), and `total_weight_kg` (150-600),
- trucks must leave the depot, collect assigned points, and return to the depot.

The complete workflow combines graph shortest-path methods and VRP heuristics.

## 2. Graph Layer (Level 1)

### 2.1 Haversine Distance Matrix
For all nodes (depot + pickup points), pairwise great-circle distances are computed using the Haversine formula.

Let `n` be the number of nodes:
- Time complexity: `O(n^2)`
- Space complexity: `O(n^2)`

### 2.2 Dijkstra
Dijkstra is used to compute shortest-path distances from the depot over the weighted graph.

Current implementation uses matrix scanning:
- Time complexity: `O(n^2)` for one source
- Space complexity: `O(n)`

With a binary heap + adjacency list this can be improved to `O((V+E) log V)`.

### 2.3 Floyd-Warshall
Floyd-Warshall computes all-pairs shortest paths.

- Time complexity: `O(n^3)`
- Space complexity: `O(n^2)`

Because this complexity is cubic, large scenarios are computationally expensive. The implementation therefore limits the Floyd-Warshall scope to a capped subset of nodes for responsiveness while keeping the algorithm demonstrably integrated.

## 3. Assignment Layer (Level 2)
Points are assigned to trucks using a balanced greedy strategy:
1. Sort points by descending demand.
2. Assign each point to the currently least-loaded truck.

If `p` is number of points and `t` is number of trucks:
- Sorting: `O(p log p)`
- Assignment: `O(p * t)`

## 4. Routing Optimization Layer (Level 4)

### 4.1 Nearest Neighbor (Initial VRP Route)
For each truck, an initial route is built by repeatedly selecting the nearest unvisited point.

For `k` points assigned to one truck:
- Time complexity: `O(k^2)`
- Space complexity: `O(k)`

### 4.2 2-opt (Route Improvement)
2-opt iteratively reverses route segments to reduce travel distance.

Typical complexity:
- Per iteration: $O(k^2)$ candidate swaps
- Total: often $O(I \times k^2)$ depending on number of improving iterations $I$

2-opt significantly improves greedy initial routes with low implementation complexity.

### 4.3 Clarke-Wright Savings (Global CVRP Implementation)
Unlike Nearest Neighbor which builds routes by assigning points to trucks heuristically beforehand, the Clarke-Wright algorithm calculates savings for the entire dataset simultaneously.
1. Each point starts as its own route extending from and returning to the depot.
2. Savings are calculated for all pairs: $S(i, j) = d_{D,i} + d_{D,j} - d_{i,j}$.
3. Points are merged into continuous routes iteratively descending by savings, ensuring maximum truck capacities are not exceeded.

This results in well-balanced "petal" shaped routes with excellent global efficiency.
- Time complexity: $O(N^2 \log N)$ due to sorting the $O(N^2)$ pairs.
- Space complexity: $O(N^2)$ for the pairwise savings matrix.

### 4.4 Algorithm Complexities Summary
| Algorithm | Layer | Time Complexity | Space Complexity |
|-----------|---|---|---|
| Nearest Neighbor | Route Init | $O(N^2)$ | $O(N)$ |
| 2-opt | Route Improve | $O(I \cdot N^2)$ | $O(N)$ |
| Clarke-Wright | Global Route & Assign | $O(N^2 \log N)$ | $O(N^2)$ |
| Dijkstra | Graph Search | $O(V^2)$ or $O(E + V \log V)$ | $O(V)$ |

### 4.5 Why Heuristics?
Vehicle Routing Problem variants are NP-hard. Exact mathematical solving becomes impractical at city scale (e.g., hundreds of points) because it runs in non-polynomial time. Heuristics (Nearest Neighbor, 2-opt, Clarke-Wright) provide strong practical solutions in acceptable runtime, which is essential for operational planning and scalability for large inputs.

## 5. Road Realism Layer
After stop ordering is optimized, route geometries are resolved by OSRM (`driving` profile):
- request uses `overview=full` and `geometries=polyline`,
- geometry is decoded server-side,
- frontend draws real road curves/intersections,
- truck animation follows decoded geometry points.

No silent straight-line fallback is used when OSRM fails.

## 6. Performance Metrics
For each truck:
- `distance_km`
- `waste_collected_kg`
- `tonnage_per_km`: Computed exactly as `collected_weight_tons / distance_km` -> `(waste_collected_kg / 1000) / distance_km`

Fleet-level metrics:
- total distance (`km`)
- total waste (`kg`)
- average efficiency (`ton/km`)
- end-to-end execution time (`ms`)

These metrics are exposed via API and displayed in the Required Tests interface.

## 7. Required Experiment Set
Three mandatory experiments are integrated:
- TEST 1: 5 trucks, 50 points
- TEST 2: 10 trucks, 100 points
- TEST 3: 20 trucks, 500 points

Data generator constraints strictly applied per node:
- 2 bins: bounds uniformly mapped between 150.0kg - 400.0kg.
- 3 bins: bounds uniformly mapped between 300.0kg - 600.0kg.

Each run produces:
- generated synthetic dataset (realistic bins/weights),
- optimized routes,
- per-truck and fleet performance metrics,
- visual replay on the map.
