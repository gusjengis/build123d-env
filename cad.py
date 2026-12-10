"""Small, editor-independent build123d workflow. Models expose `model`."""

import argparse
import os
from pathlib import Path
import runpy
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser


def execute(path, action, port=3939, output=Path("outputs")):
    # Imported project modules work just as with `python model.py`.
    sys.path.insert(0, str(path.parent))
    model = runpy.run_path(str(path), run_name="__main__").get("model")
    if model is None:
        print("Blank model. Set model = Box(20, 30, 10) to begin.", flush=True)
        return
    if action == "export":
        from build123d import export_step, export_stl

        output.mkdir(parents=True, exist_ok=True)
        export_step(model, str(output / f"{path.stem}.step"))
        export_stl(model, str(output / f"{path.stem}.stl"))
        print(f"Exported STEP and STL to {output}", flush=True)
    elif action == "show":
        from ocp_viewer import show

        show(model, names=[path.stem], port=port)
    else:
        print(f"Model built: {path.name}; volume = {model.volume:g} mm³", flush=True)


def preview(path, port, no_browser):
    from watchfiles import PythonFilter, watch

    # Never attach to or stop an unrelated server.
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", port))
    server = subprocess.Popen(
        [sys.executable, "-m", "ocp_viewer", "--host", "127.0.0.1", "--port", str(port)]
    )
    url = f"http://127.0.0.1:{port}"
    try:
        for _ in range(200):
            if server.poll() is not None:
                raise RuntimeError("Viewer exited during startup")
            try:
                with urllib.request.urlopen(url, timeout=0.5):
                    break
            except (urllib.error.URLError, TimeoutError):
                time.sleep(0.1)
        else:
            raise RuntimeError("Viewer did not become ready")
        print(f"Preview: {url} — watching {Path.cwd()} (Ctrl-C stops)", flush=True)
        if not no_browser:
            webbrowser.open(url)

        def rebuild():
            # Fresh interpreter avoids stale imported modules after saves.
            subprocess.run(
                [sys.executable, __file__, "show", str(path), "--port", str(port)],
                check=False,
                env={**os.environ, "PYTHONUNBUFFERED": "1"},
            )

        python_filter = PythonFilter(ignore_dirs=["cad-env", "outputs", ".direnv"])
        # Create watcher before first build so saves during a build aren't lost.
        changes = watch(Path.cwd(), watch_filter=python_filter, debounce=300)
        rebuild()
        for _ in changes:
            if server.poll() is not None:
                raise RuntimeError("Viewer exited")
            rebuild()
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["watch", "run", "export", "show"])
    parser.add_argument("file", nargs="?", type=Path, default=Path("model.py"))
    parser.add_argument("--port", type=int, default=3939)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--output", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    path = args.file.resolve(strict=True)
    try:
        if args.action == "watch":
            preview(path, args.port, args.no_browser)
        else:
            execute(path, args.action, args.port, args.output)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
