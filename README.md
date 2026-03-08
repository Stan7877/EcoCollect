# EcoCollect - Waste Collection Optimization Platform

Production-ready academic platform for multi-level waste collection optimization and visual simulation.

## Key Features
- 5-level backend optimization pipeline executed automatically at startup.
- Realistic synthetic city data for Casablanca with land-bounded coordinates.
- Collection point model with:
  - `latitude`
  - `longitude`
  - `number_of_bins` (2 or 3)
  - `total_weight_kg` (150-600)
- Graph algorithms:
  - Dijkstra
  - Floyd-Warshall
- VRP heuristics:
  - Nearest Neighbor
  - 2-opt improvement
- OSRM road routing (decoded polyline geometry).
- Truck animation on map routes.
- Per-truck and fleet performance metrics.

## Required Submission Experiments
Integrated predefined tests:

1. `TEST 1` - 5 trucks / 50 points
2. `TEST 2` - 10 trucks / 100 points
3. `TEST 3` - 20 trucks / 500 points

Available in:
- Frontend tab: **Required Tests**
- API endpoints: `/api/experiments/*`
- CLI script: `python scripts/run_required_tests.py`

## Quick Start

### Windows
```bat
run_project.bat
```

### Linux/macOS
```bash
chmod +x run_project.sh
./run_project.sh
```

Then open:
- Frontend: `http://localhost:5173`
- Backend: `http://localhost:5000`

## Manual Setup
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python -m pip install -r backend/requirements.txt
cd frontend && npm install && cd ..
python app.py
```

In another terminal:
```bash
cd frontend
npm run dev -- --host 0.0.0.0 --port 5173
```

## Run Tests
```bash
python -m pytest -q
```

## Run Required Experiment Batch (CLI)
```bash
python scripts/run_required_tests.py
```
Fast offline mode is default for reliability. Use live OSRM routing with:
```bash
python scripts/run_required_tests.py --online
```

Output file:
- `output/required_experiments_results.json`

## API Endpoints (Main)
- `GET /api/niveau1`
- `GET /api/niveau2`
- `GET /api/niveau3`
- `GET /api/niveau4`
- `GET /api/niveau5`
- `GET /api/snapshot`
- `POST /api/simulation/start`
- `POST /api/simulation/stop`
- `POST /api/experiments/run` (custom or predefined via `test_id`)
- `POST /api/experiments/run-all`
- `GET /api/experiments/predefined`

## Project Structure
```text
backend/
frontend/
config/
data/
tests/
documentation/
AI_conversations/
scripts/
run_project.bat
run_project.sh
```

## Documentation
- Algorithm report: `documentation/ALGORITHMS_REPORT.md`
- Demo guide: `documentation/DEMO_GUIDE.md`

## AI Transparency
- `AI_conversations/README.md`
- `AI_conversations/conversation_summary.md`

Add raw exported AI transcripts to this folder if your professor requires full logs.
