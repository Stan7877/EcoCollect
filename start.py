#!/usr/bin/env python3
"""
EcoCollect single-command launcher.

Usage:
    python start.py           # boots servers + runs required tests
    python start.py --tests-only  # runs tests offline, no servers
"""
import os
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def _run(cmd, **kwargs):
    return subprocess.check_call(cmd, **kwargs)


def install_dependencies():
    print("=== [1/4] Installing backend dependencies ===")
    for req in ("requirements.txt", "backend/requirements.txt"):
        req_path = ROOT / req
        if req_path.exists():
            _run([sys.executable, "-m", "pip", "install", "-r", str(req_path)])

    print("=== [2/4] Installing frontend dependencies ===")
    npm = "npm.cmd" if os.name == "nt" else "npm"
    frontend = ROOT / "frontend"
    if frontend.exists():
        _run([npm, "install"], cwd=frontend)
    else:
        print("  (frontend directory not found, skipping)")


def run_tests():
    print("\n=== [3/4] Running required test scenarios (offline mode) ===")
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    _run([sys.executable, str(ROOT / "scripts" / "run_required_tests.py")], env=env)


def start_servers():
    print("\n=== [4/4] Starting servers ===")
    env = dict(os.environ, PYTHONPATH=str(ROOT))

    backend_proc = subprocess.Popen(
        [sys.executable, str(ROOT / "app.py")],
        env=env,
    )
    print("  Backend started  → http://localhost:5000")

    frontend_proc = None
    npm = "npm.cmd" if os.name == "nt" else "npm"
    frontend = ROOT / "frontend"
    if frontend.exists():
        frontend_proc = subprocess.Popen(
            [npm, "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"],
            cwd=frontend,
        )
        print("  Frontend started → http://localhost:5173")

    return backend_proc, frontend_proc


def main():
    os.chdir(ROOT)
    tests_only = "--tests-only" in sys.argv

    print("╔══════════════════════════════════════╗")
    print("║   EcoCollect — Waste Route Optimizer  ║")
    print("╚══════════════════════════════════════╝\n")

    if not tests_only:
        install_dependencies()

    run_tests()

    if tests_only:
        print("\nDone (tests-only mode).")
        return

    backend_proc, frontend_proc = None, None
    try:
        backend_proc, frontend_proc = start_servers()
        print("\nAll systems running. Open http://localhost:5173 in your browser.")
        print("Press Ctrl+C to stop.")
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        for proc in (backend_proc, frontend_proc):
            if proc:
                proc.terminate()
                proc.wait()
        print("Done.")


if __name__ == "__main__":
    main()
