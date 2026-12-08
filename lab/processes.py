import contextlib
import os
import socket
import subprocess
import sys
import time

import httpx

from lab.states import ROOT, materialize


@contextlib.contextmanager
def serve(module, env):
    # Hand the already-bound socket to uvicorn so parallel runs do not race for ports.
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        sock.listen(128)
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", module + ":app", "--fd", str(sock.fileno()),
             "--log-level", "error", "--no-access-log"],
            cwd=ROOT, env={**os.environ, **env}, pass_fds=(sock.fileno(),))
        try:
            with httpx.Client(trust_env=False, timeout=0.3) as client:
                for _ in range(100):
                    if proc.poll() is not None:
                        raise RuntimeError(f"{module} exited during startup")
                    try:
                        if client.get(url + "/health").status_code == 200:
                            break
                    except httpx.TransportError:
                        pass
                    time.sleep(0.05)
                else:
                    raise RuntimeError(f"{module} did not become ready")
            yield url
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


@contextlib.contextmanager
def providers(b_wire):
    with serve("lab.simulator", {"WIRE_FORMAT": "a"}) as a:
        with serve("lab.simulator", {"WIRE_FORMAT": b_wire}) as b:
            yield {"PROVIDER_A_URL": a, "PROVIDER_B_URL": b}


@contextlib.contextmanager
def service(variant, stage, directory, urls):
    materialize(variant, stage, directory)
    paths = [str(directory), str(ROOT)]
    if os.environ.get("PYTHONPATH"):
        paths.append(os.environ["PYTHONPATH"])
    with serve("lab.service", {**urls, "PYTHONPATH": os.pathsep.join(paths),
                               "UPSTREAM_TIMEOUT": "0.20"}) as url:
        yield url
