"""Start the local Django development API as a detached process."""

from __future__ import annotations

import http.client
import os
import subprocess
import sys
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
RUNTIME_DIR = BACKEND_DIR / "var"
PID_FILE = RUNTIME_DIR / "api.pid"
LOG_FILE = RUNTIME_DIR / "api.log"
API_URL = "http://127.0.0.1:8010/healthz"


def is_healthy() -> bool:
    connection = http.client.HTTPConnection("127.0.0.1", 8010, timeout=1)
    try:
        connection.request("GET", "/healthz")
        response = connection.getresponse()
        return response.status == 200
    except OSError:
        return False
    finally:
        connection.close()


def process_exists(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def main() -> int:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    if PID_FILE.exists():
        try:
            pid = int(PID_FILE.read_text(encoding="utf-8"))
        except ValueError:
            pid = 0
        if pid and process_exists(pid) and is_healthy():
            print(f"Django API already ready (pid {pid}).")
            return 0

    python = Path(sys.executable)
    log_handle = LOG_FILE.open("a", encoding="utf-8")
    process = subprocess.Popen(  # noqa: S603
        [str(python), "manage.py", "runserver", "127.0.0.1:8010", "--noreload"],
        cwd=BACKEND_DIR,
        stdin=subprocess.DEVNULL,
        stdout=log_handle,
        stderr=subprocess.STDOUT,
        start_new_session=True,
        close_fds=True,
        env={**os.environ, "DJANGO_SETTINGS_MODULE": "config.settings.dev"},
    )
    log_handle.close()
    PID_FILE.write_text(f"{process.pid}\n", encoding="utf-8")
    for _ in range(50):
        if is_healthy():
            print(f"Django API ready at http://127.0.0.1:8010 (pid {process.pid}).")
            return 0
        if process.poll() is not None:
            print(
                f"Django API exited with status {process.returncode}; inspect {LOG_FILE}.",
                file=sys.stderr,
            )
            return 1
        time.sleep(0.1)
    print(f"Django API did not become ready; inspect {LOG_FILE}.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
