# EcoCollect — Waste Collection Route Optimization

EcoCollect is a high-performance optimization platform designed to solve the **Capacitated Vehicle Routing Problem (CVRP)** specifically for urban waste collection. The platform combines a robust Python backend with a modern React/Leaflet frontend to simulate, optimize, and visualize multi-truck waste collection routes.

## 🎯 Problem Statement
Urban waste collection is a complex logistical challenge. Inefficient routing leads to excessive fuel consumption, increased labor costs, and environmental impact. EcoCollect addresses this by optimizing the paths taken by a fleet of trucks to collect waste from scattered points while respecting truck capacities and maximizing efficiency.

## 🧠 Implemented Algorithms

The platform utilizes a multi-stage optimization pipeline:

1.  **Dijkstra / OSRM**: Underlying road network routing is handled via OpenStreetMap (OSRM), which uses Dijkstra-based variants (like Contraction Hierarchies) to find the shortest legal road segments between points.
2.  **Nearest Neighbour (NN)**: A greedy heuristic used to construct initial routes by always visiting the closest unvisited collection point.
3.  **2-opt Improvement**: An iterative refinement algorithm that "untangles" routes by swapping edges, effectively reducing the total distance after an initial construction.
4.  **Clarke–Wright Savings**: A global optimization strategy that starts with a "hub-and-spoke" model and merges routes based on the greatest distance "savings" achieved by combining them, while respecting vehicle capacity.

## 🧪 Submission Test Scenarios

The project includes three mandatory scenarios to demonstrate scalability and algorithmic performance:

| Scenario | Trucks | Collection Points | Focus |
| :--- | :--- | :--- | :--- |
| **Small** | 5 | 50 | Basic route feasibility |
| **Medium** | 10 | 100 | Multi-truck coordination |
| **Large** | 20 | 500 | High-scale optimization performance |

## 📊 Performance Metrics

EcoCollect tracks three core KPIs to evaluate route quality:

-   **Total Distance (km)**: The sum of all road segments traveled by the fleet.
-   **Collected Waste (kg)**: The total weight of waste removed from the city (enforced at 150–600 kg per point).
-   **Efficiency (tons/km)**: The primary metric of success, calculated as:
    `tons_per_km = (Total Waste in kg / 1000) / Total Distance in km`

## 🚀 Getting Started

### 1. One-Command Launch (Recommended)
The project includes an orchestrator script that installs dependencies and starts both servers:
```powershell
python start.py
```

### 2. Manual Execution
If you prefer running components separately:

**Backend:**
```bash
python -m pip install -r requirements.txt
python app.py
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

### 3. CLI Test Suite (Offline)
To run the required experiments and see raw metrics in your terminal:
```bash
python start.py --tests-only
```

## 🖥️ Frontend & Analytics
-   **Interactive Map**: A 60fps fluid visualization using Leaflet, featuring smooth truck animations that follow road curvatures.
-   **Analytics Dashboard**: Real-time charts showing truck utilization, distance distribution, and fleet-wide efficiency.
-   **Scenario Selector**: Toggle between the 50, 100, and 500 point benchmarks instantly.

## 🏗️ Project Architecture

-   **`backend/`**: Flask-based REST API.
    -   **`services/`**: Level 1-5 optimization pipeline logic.
    -   **`routing/`**: OSRM integration and polyline decoding.
    -   **`utils/`**: Geometric calculations (Haversine).
-   **`frontend/`**: Vite + React + Leaflet.
    -   **`components/`**: Custom high-performance animation layers.
-   **`scripts/`**: Batch execution and validation scripts.
-   **`data/`**: Configuration and synthetic city datasets.



