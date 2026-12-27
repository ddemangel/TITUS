"""Run shipped TITUS programs in fresh directories using ephemeral environment secrets."""

import os
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

from .syntax import TitusError

APPS = Path(__file__).parent / "apps"
CASES = ("stock", "budget", "agent", "outbox", "status")
STEPS = {
    "orders": ["main"],
    "vault": ["seal", "open"],
    "sign": ["sign", "verify"],
    "database": ["import", "list"],
    "api": ["server", "client"],
    "audit": ["audit", "verify"],
    **{name: ["before", "main"] for name in CASES},
    "schema": ["setup", "before", "main"],
    "meter": ["main"],
}


def create(name, target):
    if target.exists() or target.is_symlink():
        raise TitusError("choose a new project directory")
    shutil.copytree(APPS / name, target)


def _api(folder, env, *, shop=False):
    # The kernel chooses and reserves the actual port. No external network required.
    if shop:
        _step(folder / "setup.titus", env)
    server = folder / "server.titus"
    client = folder / "client.titus"
    source = (
        server.read_text(encoding="utf-8")
        .replace(":8765", ":0")
        .replace("handle, 0)", "handle, 7)" if shop else "handle, 3)")
    )
    server.write_text(source, encoding="utf-8")
    with subprocess.Popen(
        [sys.executable, "-m", "titus", server],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    ) as proc:
        try:
            first = proc.stdout.readline().strip()
            if not first.startswith("TITUS API http://127.0.0.1:"):
                raise TitusError("local API failed to start")
            port = int(first.rsplit(":", 1)[1])
            client.write_text(
                client.read_text(encoding="utf-8").replace(":8765", f":{port}"), encoding="utf-8"
            )
            output = _step(client, env)
            _, errors = proc.communicate(timeout=10)
            expected = ["created", "ready", '[{"id":42,"name":"Carnet"}]']
            if shop:
                from contextlib import closing

                output = "\n".join(
                    line.partition(": ")[2] if line.startswith("line ") else line
                    for line in output.splitlines()
                )

                expected = [
                    "A5 | Carnet | 650 cents",
                    "B2 | Stylo | 180 cents",
                    "applied",
                    "replay",
                    "replay",
                    "HTTP 403",
                    "HTTP 409",
                    "8",
                ]
                with closing(sqlite3.connect(folder / "shop.db")) as db:
                    rows = db.execute("SELECT id, sku, qty, total FROM orders").fetchall()
                    if rows != [("WEB-42", "A5", 2, 1300)] or db.execute(
                        "SELECT count(*) FROM __titus_once_v1"
                    ).fetchone() != (1,):
                        raise TitusError("shop did not commit exactly one receipt and order")
            if proc.returncode or errors or output.splitlines() != expected:
                raise TitusError("unexpected response from local API")
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
    if shop:
        print("WEB-42 • 3 deliveries with the same exact ID")
        print("\n".join(output.splitlines()[:5]))
        print("Edited message refused (403) • conflicting retry refused (409)")
        print("1 order • 1300 cents • 8 notebooks left")
        print("Reuse the exact ID. An extra space creates a different ID.")
    else:
        print("API • POST + 2 GET")
        print(output)


def _step(path, env, reject=None):
    proc = subprocess.run(
        [sys.executable, "-m", "titus", path], env=env, capture_output=True, timeout=30, text=True
    )
    if reject:
        if proc.returncode != 1 or reject not in proc.stderr:
            raise TitusError("modified data should have been rejected")
        return ""
    if proc.returncode or proc.stderr:
        raise TitusError(proc.stderr.strip() or "demo failed")
    return proc.stdout.strip()


def _schema(folder, env):
    if sqlite3.sqlite_version_info < (3, 37, 0):
        raise TitusError("schema demo requires SQLite 3.37 or newer")
    # All writes in this demonstration go to separate disposable copies.
    _step(folder / "setup.titus", env)
    snapshot = folder / "orders.db"
    original = snapshot.read_bytes()
    for example, expected in (("before", "Paris"), ("main", "Nice")):
        directory = folder / example
        directory.mkdir()
        program = directory / (example + ".titus")
        shutil.copyfile(folder / program.name, program)
        shutil.copyfile(snapshot, directory / "orders.db")
        check = subprocess.run(
            [sys.executable, "-m", "titus", "check", program, "--against", snapshot],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if snapshot.read_bytes() != original:
            raise TitusError("snapshot changed")
        if example == "before":
            if check.returncode != 1 or "schema mismatch" not in check.stderr:
                raise TitusError("expected an incompatible layout")
            print("Avant • " + check.stderr.splitlines()[0])
            print("En ignorant le diagnostic sur une copie de test")
        else:
            if check.returncode or "SQLite column layout matched" not in check.stdout:
                raise TitusError("layout check unexpectedly failed")
            print("Après • colonnes nommées et schéma vérifié")
        output = _step(program, env)
        if output.splitlines()[0] != "Livraison = " + expected:
            raise TitusError("unexpected delivery address")
        print(output)


def _compiler():
    from .compiler import build
    from .direct import build_direct
    from .targets import host_target

    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        program = root / "order.titus"
        shutil.copyfile(APPS / "orders/main.titus", program)
        reference = _step(program, os.environ.copy())
        for compile_program in (build, build_direct):
            binary = compile_program(program)
            result = subprocess.run([binary], cwd=root, text=True, capture_output=True, timeout=30)
            if result.returncode or result.stderr or result.stdout.strip() != reference:
                raise TitusError("compiled result differs from the interpreter")
        print(reference)
        print(f"PASS • interpreter = C11 = direct ({host_target()})")


def _stream():
    """Run the program against a fixture on an ephemeral loopback port."""
    import json
    import threading
    import time
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class Sensor(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path not in paths:
                self.send_error(404)
                return
            index = paths[self.path]
            # Deliberately vary response times. Each station reports ASCII data.
            time.sleep(0.005 * (1 + index % 4))
            entry = {"id": str(index), "report": f"station={index:02} OK temp=18.4 C\n" * 128}
            payload = json.dumps(entry).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    paths = {f"/log/{i}": i for i in range(1, 25)}
    with (
        tempfile.TemporaryDirectory() as work,
        ThreadingHTTPServer(("127.0.0.1", 0), Sensor) as service,
    ):
        p = Path(work) / "stream.titus"
        p.write_text(
            (APPS / "stream/main.titus")
            .read_text(encoding="utf-8")
            .replace(":8765", f":{service.server_port}"),
            encoding="utf-8",
        )
        thread = threading.Thread(target=service.serve_forever, args=(0.05,))
        thread.start()
        try:
            result = _step(p, os.environ.copy())
        finally:
            service.shutdown()
            thread.join()
    if result.splitlines()[:3] != ["Received = 25", "Replays = 1", "Verified = 24"]:
        raise TitusError("unexpected archive counts")
    print(result)


def demo(name, source=False):
    if name == "shop":
        if source:
            for step in ("setup", "server", "client"):
                print(f"# shop/{step}.titus")
                print((APPS / "shop" / (step + ".titus")).read_text(encoding="utf-8"))
            return
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work) / "shop"
            create("shop", folder)
            return _api(
                folder, {**os.environ, "TITUS_KEY_PASSWORD": secrets.token_hex(32)}, shop=True
            )
    if name == "stream":
        if source:
            print((APPS / "stream/main.titus").read_text(encoding="utf-8"), end="")
            return
        return _stream()
    if name == "compiler":
        if source:
            print((APPS / "orders/main.titus").read_text(encoding="utf-8"), end="")
            return
        return _compiler()
    for item in STEPS if name == "all" else CASES if name == "cases" else [name]:
        if source:
            for step in STEPS[item]:
                print(f"# {item}/{step}.titus")
                print((APPS / item / (step + ".titus")).read_text(encoding="utf-8"))
            continue
        if name in ("cases", "all"):
            print(f"\n── {item.upper()} ──")
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work) / item
            create(item, folder)
            env = {**os.environ, "TITUS_KEY_PASSWORD": secrets.token_hex(32)}
            if item == "schema":
                if name == "all" and sqlite3.sqlite_version_info < (3, 37, 0):
                    print("Schema demo skipped: SQLite 3.37+ required")
                    continue
                _schema(folder, env)
                continue
            if item == "meter":
                expected = "Readings = 2\nEnergy = 1.35 kWh\nOver threshold = True"
                for pass_id, applied in ((1, 2), (2, 0)):
                    result = _step(folder / "main.titus", env)
                    if (
                        not result.endswith(expected)
                        or result.count(" applied") != applied
                        or result.count(" replay") != 3 - applied
                        or "C-01 rejected" not in result
                    ):
                        raise TitusError("unexpected metering result")
                    print(f"Import {pass_id}")
                    print(result)
                continue
            if item == "api":
                _api(folder, env)
                continue
            for step in STEPS[item]:
                if item in CASES:
                    print("Avant" if step == "before" else "Avec la correction")
                print(_step(folder / (step + ".titus"), env))
            if item == "vault":
                if (folder / "sample.bin").read_bytes() != (folder / "recovered.bin").read_bytes():
                    raise TitusError("restored bytes do not match")
                print("Restitution vérifiée octet par octet")
            if item in ("sign", "audit"):
                doc, error = (
                    ("document.txt", "signature rejected")
                    if item == "sign"
                    else ("report.csv", "report changed")
                )
                with (folder / doc).open("ab") as file:
                    file.write(b"!")
                _step(folder / "verify.titus", env, error)
                print("Modification détectée")
