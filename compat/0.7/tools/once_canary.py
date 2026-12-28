"""Reproduce retries, competing reservations and process death with a real SQLite file."""

import json
import sqlite3
import subprocess
import sys
import tempfile
import time
from collections import Counter
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SQL = """
CREATE TABLE IF NOT EXISTS wallet (balance INTEGER);
CREATE TABLE IF NOT EXISTS jobs (name TEXT, cost INTEGER);
INSERT INTO wallet VALUES (100);
"""
SOURCE = """allow database "local.db"
db = database("local.db")
db sql
  CREATE TABLE IF NOT EXISTS wallet (balance INTEGER)
db sql
  CREATE TABLE IF NOT EXISTS jobs (name TEXT, cost INTEGER)
cost = 70
job = "A"
result = once(db, "équipe/東京", job)
  db sql
    UPDATE wallet SET balance = balance - {cost} WHERE balance >= {cost}
  db sql
    INSERT INTO jobs VALUES ({job}, {cost})
print result
"""
# This test hook pauses the real interpreter after its first business write.
PAUSE = """
import pathlib, sqlite3, sys, time
from titus import run
file=pathlib.Path(sys.argv[1])
connect=sqlite3.connect
class Witness(sqlite3.Connection):
    def execute(self, query, *params):
        cur=super().execute(query, *params)
        if query.startswith("UPDATE wallet "):
            assert self.in_transaction and cur.rowcount==1
            assert self.execute("SELECT balance FROM wallet").fetchone()==(30,)
            (file.parent/"paused").touch()
            time.sleep(60)
        return cur
sqlite3.connect=lambda *a, **k: connect(*a, factory=Witness, **k)
run(file.read_text(),file.parent)
"""
# The pause hook observes the write inside the transaction. TITUS itself prevents
# application code from querying its internal table.


def state(folder):
    with closing(sqlite3.connect(folder / "local.db")) as db:
        balance = db.execute("SELECT balance FROM wallet").fetchone()[0]
        jobs = db.execute("SELECT name, cost FROM jobs").fetchall()
        exists = db.execute(
            "SELECT name FROM sqlite_master WHERE name='__titus_once_v1'"
        ).fetchone()
        receipts = db.execute("SELECT count(*) FROM __titus_once_v1").fetchone()[0] if exists else 0
        assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        return [balance, len(jobs), sum(x[1] for x in jobs), receipts]


def prepare(folder, direct=False, bytecode=False):
    from titus.compiler import build

    with closing(sqlite3.connect(folder / "local.db")) as db:
        db.executescript(SQL)
    commands = {}
    for job in ("A", "B"):
        f = folder / (job + ".titus")
        f.write_text(SOURCE.replace('job = "A"', f'job = "{job}"'), encoding="utf-8")
        commands[job] = ([sys.executable, "-m", "titus", f], [build(f)])
        if direct:
            from titus.direct import build_direct

            commands[job] += ([build_direct(f)],)
        if bytecode:
            from titus.bytecode import build_bytecode

            commands[job] += ([sys.executable, "-I", build_bytecode(f)],)
    return commands


def compete(folder, both, direct=False, bytecode=False):
    commands = prepare(folder, direct, bytecode)
    width = len(commands["A"])
    processes = []
    try:
        # Force the independent CLI and native processes to contend for the same lock.
        with closing(sqlite3.connect(folder / "local.db")) as lock:
            lock.execute("BEGIN IMMEDIATE")
            for n in range(24):
                job = "B" if both and (n // width) % 2 else "A"
                processes.append(
                    subprocess.Popen(
                        commands[job][n % width],
                        cwd=ROOT,
                        text=True,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                    )
                )
            time.sleep(1)
            assert all(p.poll() is None for p in processes)
            lock.commit()
        counts = Counter()
        for p in processes:
            out, err = p.communicate(timeout=15)
            assert p.returncode == 0 and not err, (out, err)
            counts[out.strip()] += 1
        assert counts == (
            {"applied": 1, "replay": 11, "rejected": 12} if both else {"applied": 1, "replay": 23}
        ), counts
        check = state(folder)
        assert check == [30, 1, 70, 1], check
        return {
            "native": 24 // width,
            "interpreter": 24 // width,
            **({"direct": 24 // width} if direct else {}),
            **({"bytecode": 24 // width} if bytecode else {}),
            "counts": dict(sorted(counts.items())),
            "state": check,
        }
    finally:
        for p in processes:
            if p.poll() is None:
                p.kill()
                p.wait()


def crash(folder, direct=False, bytecode=False):
    interpreted, native, *others = prepare(folder, direct, bytecode)["A"]
    p = subprocess.Popen([sys.executable, "-c", PAUSE, interpreted[-1]], cwd=ROOT)
    try:
        deadline = time.monotonic() + 15
        while not (folder / "paused").exists():
            if p.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError("interruption point not reached")
            time.sleep(0.01)
    finally:
        if p.poll() is None:
            p.kill()
        p.wait()
    interrupted = state(folder)
    assert interrupted == [100, 0, 0, 0], interrupted
    results = [
        subprocess.check_output(cmd, cwd=ROOT, text=True, timeout=10).strip()
        for cmd in (*others, native, interpreted)
    ]
    assert results == ["applied", "replay"] + ["replay"] * len(others)
    final = state(folder)
    assert final == [30, 1, 70, 1], final
    sequence = "direct_then_native_then_interpreter" if direct else "native_then_interpreter"
    if bytecode:
        sequence = ("direct_then_" if direct else "") + "bytecode_then_native_then_interpreter"
    return {"after_abrupt_exit": interrupted, sequence: results, "state": final}


def main():
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--direct", action="store_true", help="include the direct compiler in the 24 processes"
    )
    parser.add_argument("--bytecode", action="store_true", help="include isolated .pyz apps")
    args = parser.parse_args()
    direct, bytecode = args.direct, args.bytecode
    sys.path.insert(0, str(ROOT))
    data = {"state_columns": ["balance", "jobs", "committed_cost", "receipts"]}
    if not __debug__:
        raise RuntimeError("enable Python assertions")
    for action, fn in [
        ("single_id", lambda f: compete(f, False, direct, bytecode)),
        ("two_ids", lambda f: compete(f, True, direct, bytecode)),
        ("crash", lambda f: crash(f, direct, bytecode)),
    ]:
        with tempfile.TemporaryDirectory() as work:
            data[action] = fn(Path(work))
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
