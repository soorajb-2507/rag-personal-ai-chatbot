#!/usr/bin/env python3
"""
Personal AI Knowledge Assistant - Application Launcher
Starts both the FastAPI Backend and React+Vite Frontend servers.
"""

import os
import sys
import time
import subprocess
import webbrowser
import signal
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIR = ROOT_DIR / "frontend"

def get_python_executable():
    venv_python = ROOT_DIR / ".venv" / ("Scripts" if os.name == "nt" else "bin") / ("python.exe" if os.name == "nt" else "python")
    if venv_python.exists():
        return str(venv_python)
    return sys.executable

def check_frontend_dependencies():
    node_modules = FRONTEND_DIR / "node_modules"
    if not node_modules.exists():
        print("[*] Installing frontend dependencies (npm install)...")
        npm_cmd = "npm.cmd" if os.name == "nt" else "npm"
        subprocess.run([npm_cmd, "install"], cwd=FRONTEND_DIR, check=True)

def main():
    print("=" * 64)
    print("       Personal AI Knowledge Assistant - Launcher")
    print("=" * 64)
    print()

    python_exec = get_python_executable()
    print(f"[*] Using Python: {python_exec}")

    # Check frontend npm packages
    check_frontend_dependencies()

    print()
    print("[1/2] Starting FastAPI Backend on http://127.0.0.1:8000 ...")
    backend_cmd = [
        python_exec,
        "-m",
        "uvicorn",
        "backend.main:app",
        "--host",
        "127.0.0.1",
        "--port",
        "8000",
        "--reload"
    ]
    backend_process = subprocess.Popen(
        backend_cmd,
        cwd=ROOT_DIR,
        env=os.environ.copy()
    )

    time.sleep(2)

    print("[2/2] Starting React Frontend on http://localhost:5173 ...")
    npm_cmd = "npm.cmd" if os.name == "nt" else "npm"
    frontend_process = subprocess.Popen(
        [npm_cmd, "run", "dev"],
        cwd=FRONTEND_DIR,
        env=os.environ.copy()
    )

    print()
    print("=" * 64)
    print("  Application running!")
    print("  - Backend API:  http://127.0.0.1:8000")
    print("  - API Docs:     http://127.0.0.1:8000/docs")
    print("  - Frontend UI:  http://localhost:5173")
    print("  Press Ctrl+C in this terminal to stop both servers.")
    print("=" * 64)
    print()

    time.sleep(2)
    webbrowser.open("http://localhost:5173")

    def handle_exit(signum, frame):
        print("\n[*] Shutting down servers...")
        try:
            backend_process.terminate()
        except Exception:
            pass
        try:
            frontend_process.terminate()
        except Exception:
            pass
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_exit)
    signal.signal(signal.SIGTERM, handle_exit)

    try:
        while True:
            time.sleep(1)
            # If any process terminated prematurely, exit
            if backend_process.poll() is not None or frontend_process.poll() is not None:
                break
    except KeyboardInterrupt:
        handle_exit(None, None)

if __name__ == "__main__":
    main()
