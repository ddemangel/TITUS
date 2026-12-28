"""Contract checks shared across the new optional targets and existing runtimes."""

import importlib.util
import io
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
import zipfile
from contextlib import closing, redirect_stdout
from decimal import Decimal, localcontext
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from titus import TitusError, run
from titus.bytecode import build_bytecode
from titus.compiler import build
from titus.cross import cross_build
from titus.direct import build_direct
from titus.interpreter import range_total
from titus.targets import TARGETS, host_target

ROOT = Path(__file__).resolve().parents[1]


class Programs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="TITUS 04 ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / "unit.titus"

    def compile(self, source, name="unit.pyz"):
        self.src.write_text(source, encoding="utf-8")
        return Path(build_bytecode(self.src, self.root / name))

    def launch(self, archive, rc=0):
        proc = subprocess.run(
            [sys.executable, "-I", archive],
            capture_output=True,
            text=True,
            timeout=20,
            cwd=self.root.parent,
        )
        self.assertEqual(proc.returncode, rc, proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        if not rc:
            self.assertFalse(proc.stderr)
        return proc.stderr if rc else proc.stdout

    def both(self, source, expect):
        buf = io.StringIO()
        with redirect_stdout(buf):
            run(source, self.root)
        self.assertEqual(expect, buf.getvalue())
        archive = self.compile(source)
        self.src.unlink()
        self.assertEqual(self.launch(archive), expect)

    def test_numeric(self):
        self.both(
            """print 0.1 + 0.2
print 9 / 4
try
  print 1 / 0
catch e
  print "caught"
if true
  print 1
else
  print 2""",
            "0.3\n2.25\ncaught\n1\n",
        )

    def test_records(self):
        self.both(
            '''type Record
  cost: number
  name: text
function adjust(x)
  x.cost = x.cost + 0.25
  return x
items = [Record(1,"Menton")]
a = adjust(items[0])
print "{a.name} {a.cost}"
print(items[0].cost, len(items))
try
  a.cost = "bad"
catch e
  print "bad cost"''',
            "Menton 1.25\n1.25 1\nbad cost\n",
        )

    def test_immutable_output(self):
        a = self.compile("print 123")
        b = self.compile("print 123", "two.pyz")
        self.assertEqual(a.read_bytes(), b.read_bytes())
        with zipfile.ZipFile(a) as z:
            self.assertEqual(z.read("_titus_app.pyc")[:4], importlib.util.MAGIC_NUMBER)
            self.assertNotIn("unit.titus", z.namelist())
        with self.assertRaises(TitusError):
            self.compile("print 999")
        self.assertEqual(self.launch(a), "123\n")

    def test_literals(self):
        self.both(
            '''print "東京 ""quote"" {{x}} ' + name"
print "module.path"
print "é"''',
            """東京 "quote" {x} ' + name
module.path
é
""",
        )

    def test_permission(self):
        (self.root / "hidden").write_text("private")
        msg = self.launch(self.compile('print read_text("hidden")'), 1)
        self.assertIn("permission", msg)
        self.assertNotIn("private", msg)
        self.assertIn("line 1", msg)

    def test_orders(self):
        src = (ROOT / "titus/apps/orders/main.titus").read_text(encoding="utf-8")
        self.both(src, "REFUS | 42 | 20 carnets\n1\n42 | 2 carnets\n")

    def test_meter(self):
        shutil.copytree(ROOT / "titus/apps/meter", self.root, dirs_exist_ok=True)
        a = build_bytecode(self.root / "main.titus")
        first = self.launch(a)
        self.assertEqual(first.count(" applied"), 2)
        again = self.launch(a)
        self.assertEqual(again.count(" replay"), 3)
        self.assertIn("C-01 rejected", again)
        self.assertIn("Energy = 1.35 kWh", again)
        csv = self.root / "events.csv"
        csv.write_text("id,wh\nA-01,800\n")
        self.assertIn("once conflict", self.launch(a, 1))
        csv.write_text("id,wh\nD-01,9223372036854775807\n")
        self.assertIn("D-01 rejected", self.launch(a))
        csv.write_text("id,wh\nD-01,0.5\n")
        self.assertIn("only integers", self.launch(a, 1))
        with closing(sqlite3.connect(self.root / "meter.db")) as db:
            self.assertEqual(db.execute("SELECT wh FROM totals").fetchall(), [(1350,)])
            self.assertEqual(db.execute("SELECT count(*) FROM readings").fetchone(), (2,))

    def test_shadow(self):
        self.both(
            """function alt(a,b)
  return [a,b]
function demo(range)
  return sum(range(4,8))
function size(sum)
  return sum(range(0,7))
print demo(alt)
print size(len)""",
            "12\n7\n",
        )

    def test_large(self):
        self.both("print sum(range(1,1000000001))", "500000000500000000\n")

    def test_decimal_context(self):
        with localcontext() as ctx:
            for precision in (1, 3, 28):
                ctx.prec = precision
                for a in range(-24, 17):
                    for b in range(-10, 26):
                        self.assertEqual(
                            range_total(Decimal(a), Decimal(b)),
                            sum(map(Decimal, range(a, b)), Decimal(0)),
                        )

    @unittest.skipUnless(host_target() in TARGETS, "unsupported native assembly target")
    def test_native_ranges(self):
        self.src.write_text("""print sum(range(1,1000000001))
print sum(range(-8,8))
print sum(range(7,4))
print sum(range(-4,-2))""")
        for compiler in (build, build_direct):
            binary = compiler(self.src)
            result = subprocess.check_output([binary], text=True, timeout=10)
            self.assertEqual(result, "500000000500000000\n-8\n0\n-7\n")

    @unittest.skipUnless(host_target() in TARGETS, "unsupported native assembly target")
    def test_prefix_overflow(self):
        self.src.write_text("print sum(range(-4294967296,4294967297))")
        for compiler in (build, build_direct):
            result = subprocess.run(
                [compiler(self.src)], capture_output=True, text=True, timeout=10
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("too large", result.stderr)

    def test_cross_profile(self):
        with patch("subprocess.run", side_effect=AssertionError):
            for target in ("wasm32-wasi", "windows-x86_64"):
                with self.assertRaisesRegex(TitusError, "excludes"):
                    cross_build(ROOT / "examples/orders.titus", self.root / "build", target)
        self.src.write_text("print 1")
        with patch("subprocess.run", side_effect=FileNotFoundError):
            with self.assertRaisesRegex(TitusError, "Zig"):
                cross_build(self.src, None, "wasm32-wasi")
        self.assertFalse(self.src.with_suffix(".wasm").exists())

    def test_many(self):
        hits = []
        gate = threading.Barrier(2, timeout=4)

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                hits.append(self.path)
                gate.wait()
                body = self.path[1:].encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            worker = threading.Thread(target=server.serve_forever)
            worker.start()
            try:
                origin = f"http://127.0.0.1:{server.server_port}"
                pre = f'allow network "{origin}"\nx="{origin}"\n'
                self.both(
                    pre
                    + '''print get_json_many([x+"/91",x+"/27"])
print get_json_many([])
try
  get_json_many([x+"/42","https://example.org"])
catch err
  print "blocked"
try
  get_json_many(range(1,18))
catch err
  print "limit"''',
                    "[91, 27]\n[]\nblocked\nlimit\n",
                )
                self.assertEqual(sorted(hits), ["/27", "/27", "/91", "/91"])
            finally:
                server.shutdown()
                worker.join()

    def test_packages(self):
        from titus import packages

        lib = self.root / "prices.titus"
        lib.write_text("function discount(x)\n  return x - 0.25")
        packages.add(self.root, lib)
        src = "use prices\nprint discount(1)"
        app = self.compile(src)
        (self.root / "modules/prices.titus").write_text("function discount(x)\n  return x")
        with self.assertRaisesRegex(TitusError, "changed"):
            self.compile(src, "next.pyz")
        self.assertEqual(self.launch(app), "0.75\n")

    def test_bytecode_api(self):
        api = ROOT / "titus/apps/api"
        src = (
            (api / "server.titus")
            .read_text()
            .replace(":8765", ":0")
            .replace("handle, 0)", "handle, 3)")
        )
        app = self.compile(src)
        with subprocess.Popen(
            [sys.executable, "-I", app], text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        ) as server:
            try:
                status = server.stdout.readline().strip()
                self.assertTrue(status.startswith("TITUS API http://127.0.0.1:"), status)
                port = int(status.rsplit(":", 1)[1])
                client = (api / "client.titus").read_text().replace(":8765", f":{port}")
                self.assertEqual(
                    self.launch(self.compile(client, "client.pyz")),
                    'created\nready\n[{"id":42,"name":"Carnet"}]\n',
                )
                _, err = server.communicate(timeout=10)
                self.assertEqual(server.returncode, 0, err)
                self.assertFalse(err)
            finally:
                if server.poll() is None:
                    server.kill()
                    server.wait()

    def test_five_incidents(self):
        from titus.demos import CASES

        for incident in CASES:
            for variant in ("before", "main"):
                with self.subTest(case=incident, variant=variant):
                    src = (ROOT / "titus/apps" / incident / (variant + ".titus")).read_text(
                        encoding="utf-8"
                    )
                    expected = io.StringIO()
                    with redirect_stdout(expected):
                        run(src, self.root)
                    output = self.launch(self.compile(src, incident + variant + ".pyz"))
                    self.assertEqual(output, expected.getvalue())

    def test_import_persistent(self):
        shutil.copytree(ROOT / "titus/apps/database", self.root, dirs_exist_ok=True)
        a = build_bytecode(self.root / "import.titus")
        b = build_bytecode(self.root / "list.titus")
        for _ in range(2):
            self.assertIn("import\n3", self.launch(a))
            result = self.launch(b)
            self.assertIn("O'Neil", result)
            self.assertEqual(len(result.splitlines()), 3)
            self.assertIn("東京", result)
