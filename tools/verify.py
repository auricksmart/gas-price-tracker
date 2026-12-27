"""Run the offline tests and start a short-lived loopback Streamlit server."""

import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


def check_startup():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    command = [
        sys.executable, "-m", "streamlit", "run", "app.py",
        "--server.headless=true", "--server.address=127.0.0.1",
        f"--server.port={port}", "--server.fileWatcherType=none",
    ]
    server = subprocess.Popen(command, cwd=ROOT, env={**os.environ, "EIA_API_KEY": ""})
    url = f"http://127.0.0.1:{port}"
    try:
        for _ in range(100):
            if server.poll() is not None:
                raise RuntimeError("Streamlit exited before it was ready.")
            try:
                with urlopen(url + "/_stcore/health", timeout=1) as health:
                    if health.read() == b"ok":
                        break
            except OSError:
                pass
            time.sleep(0.2)
        else:
            raise TimeoutError("Streamlit did not become healthy.")
        with urlopen(url, timeout=5) as page:
            assert page.status == 200
        print("Streamlit returned HTTP 200 and passed the health check.", flush=True)
    finally:
        if server.poll() is None:
            if os.name == "nt":
                # Windows venv launchers can have a second Python process.
                subprocess.run(["taskkill", "/PID", str(server.pid), "/T", "/F"], check=True)
            else:
                server.terminate()
        server.wait(timeout=10)
    with socket.socket() as sock:
        assert sock.connect_ex(("127.0.0.1", port)) != 0, "Server still running"


if __name__ == "__main__":
    subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT, check=True)
    check_startup()
