"""Run inside nix develop: python tests/smoke.py."""

import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

from websockets.sync.client import connect

CAD = Path(__file__).resolve().parents[1] / "cad.py"


def run(*args, cwd):
    return subprocess.run(
        [sys.executable, str(CAD), *args], cwd=cwd,
        check=True, capture_output=True, text=True,
    ).stdout


with tempfile.TemporaryDirectory(prefix="cad-smoke-") as temp:
    root = Path(temp)
    model = root / "model.py"
    model.write_text("model = None\n")
    assert "Blank model" in run("run", str(model), cwd=root)
    (root / "dimensions.py").write_text("width = 10\n")
    model.write_text("from build123d import Box\nfrom dimensions import width\nmodel = Box(width, 20, 30)\n")
    assert "6000" in run("run", str(model), cwd=root)
    run("export", str(model), cwd=root)
    assert (root / "outputs/model.step").stat().st_size > 1000
    assert (root / "outputs/model.stl").stat().st_size > 100
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    with (root / "watch.log").open("w+") as log:
        process = subprocess.Popen(
            [sys.executable, str(CAD), "watch", str(model), "--no-browser", "--port", str(port)],
            cwd=root, stdout=log, stderr=subprocess.STDOUT,
            env={**os.environ, "PYTHONUNBUFFERED": "1"},
        )
        try:
            url = f"http://127.0.0.1:{port}"
            for _ in range(200):
                assert process.poll() is None, (root / "watch.log").read_text()
                try:
                    with urllib.request.urlopen(url, timeout=0.5) as response:
                        assert b"<html" in response.read().lower()
                    break
                except (urllib.error.URLError, TimeoutError):
                    time.sleep(0.1)
            else:
                raise AssertionError("Viewer failed to start")
            with connect(f"ws://127.0.0.1:{port}", max_size=2**28) as browser:
                browser.send("L:test browser")

                def scene():
                    deadline = time.monotonic() + 30
                    while True:
                        payload = browser.recv(timeout=max(0.1, deadline - time.monotonic()))
                        if '"shapes"' in payload:
                            return payload

                first = scene()
                (root / "dimensions.py").write_text("width = 15\n")
                second = scene()
                assert first != second, "Imported module save didn't change geometry"
                model.write_text("this is invalid python !!!\n")
                for _ in range(200):
                    if "SyntaxError" in (root / "watch.log").read_text():
                        break
                    time.sleep(0.1)
                else:
                    raise AssertionError("Syntax error wasn't reported")
                model.write_text("from build123d import Box\nmodel = Box(5, 5, 5)\n")
                assert scene() != second, "Watcher didn't recover after syntax error"
            # A fresh browser must receive current model without another save.
            with connect(f"ws://127.0.0.1:{port}", max_size=2**28) as browser:
                browser.send("L:test reopened browser")
                scene()
        finally:
            process.send_signal(signal.SIGINT)
            process.wait(timeout=15)
        with socket.socket() as probe:
            assert probe.connect_ex(("127.0.0.1", port)) != 0, "Server leaked after shutdown"

print("PASS: blank model, geometry, STEP/STL, viewer page, live saves, imported modules, error recovery, browser reconnect, cleanup")
