#!/usr/bin/env python3
"""
Start (or restart) the OpenCheckAI FastAPI backend.

Usage:
    python3 scripts/start_backend.py            # start if not running
    python3 scripts/start_backend.py --restart  # kill and restart
    python3 scripts/start_backend.py --stop     # stop
"""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
HOST = os.getenv("OPENCHECKAI_HOST", "0.0.0.0")
PORT = int(os.getenv("OPENCHECKAI_BACKEND_PORT", "8000"))
PID_FILE = BASE_DIR / "data" / "backend.pid"
LOG_FILE = BASE_DIR / "data" / "backend.log"


def _running_pid() -> int | None:
    if PID_FILE.exists():
        try:
            pid = int(PID_FILE.read_text().strip())
        except (ValueError, OSError):
            return None
        try:
            os.kill(pid, 0)
            return pid
        except OSError:
            return None
    return None


def stop() -> None:
    pid = _running_pid()
    if pid:
        try:
            os.kill(pid, signal.SIGTERM)
            for _ in range(30):
                time.sleep(0.2)
                try:
                    os.kill(pid, 0)
                except OSError:
                    break
            else:
                os.kill(pid, signal.SIGKILL)
            print(f"Stopped backend (pid {pid})")
        except OSError as exc:
            print(f"Could not stop backend: {exc}")
    else:
        print("Backend was not running")
    PID_FILE.unlink(missing_ok=True)


def start(restart: bool = False) -> None:
    if restart:
        stop()

    existing = _running_pid()
    if existing:
        print(f"Backend already running (pid {existing}) on port {PORT}")
        return

    PID_FILE.parent.mkdir(parents=True, exist_ok=True)
    log = open(LOG_FILE, "ab")
    env = dict(os.environ)
    env.setdefault("PYTHONUNBUFFERED", "1")

    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.main:app",
            "--host",
            HOST,
            "--port",
            str(PORT),
        ],
        cwd=str(BASE_DIR),
        stdout=log,
        stderr=subprocess.STDOUT,
        env=env,
        start_new_session=True,
    )
    PID_FILE.write_text(str(process.pid))

    # Wait for the health endpoint so callers know it is actually up.
    import urllib.error
    import urllib.request

    for _ in range(90):
        time.sleep(1)
        if process.poll() is not None:
            print(f"Backend exited during startup. See {LOG_FILE}")
            return
        try:
            with urllib.request.urlopen(
                f"http://127.0.0.1:{PORT}/health", timeout=2
            ) as resp:
                if resp.status == 200:
                    print(f"Backend ready on http://{HOST}:{PORT} (pid {process.pid})")
                    return
        except (urllib.error.URLError, OSError):
            continue

    print(f"Backend did not become healthy in time. See {LOG_FILE}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--restart", action="store_true")
    parser.add_argument("--stop", action="store_true")
    args = parser.parse_args()

    if args.stop:
        stop()
    else:
        start(restart=args.restart)
