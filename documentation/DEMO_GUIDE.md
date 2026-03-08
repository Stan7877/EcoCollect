# Demo Guide (Final Submission)

## 1. Launch
1. Run `run_project.bat` (Windows) or `run_project.sh` (Linux/macOS).
2. Open:
   - Frontend: `http://localhost:5173`
   - Backend API: `http://localhost:5000`

## 2. Required Tests Demonstration Flow
1. Go to **Required Tests** tab.
2. Run:
   - **TEST 1** (5 trucks / 50 points)
   - **TEST 2** (10 trucks / 100 points)
   - **TEST 3** (20 trucks / 500 points)
3. Optionally run **Run All Required Tests**.

## 3. What to Show in Video
1. Application startup.
2. One-click test execution.
3. Map with depot, points, and route geometry.
4. Truck motion on the computed routes.
5. Per-truck table:
   - distance,
   - collected waste,
   - tonnage per km.
6. Fleet summary:
   - total distance,
   - total waste,
   - average efficiency,
   - execution time.

## 4. Optional CLI Demonstration
Run:
```bash
python scripts/run_required_tests.py
```

This prints test summaries and exports:
- `output/required_experiments_results.json`
