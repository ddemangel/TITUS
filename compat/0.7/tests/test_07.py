"""Release checks for 0.7. Exercise the public commands, including expected failures."""

import json
import os
import subprocess
import tempfile
import tomllib
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from titus import TitusError, __version__, run, sql
from titus.cli import main
from titus.convert import translate
from titus.direct import build_direct
from titus.portable import ensure
from titus.targets import TARGETS, host_target

ROOT = Path(__file__).resolve().parents[1]
COOKBOOK = ROOT / "examples/quickstart"
ORDER = COOKBOOK / "04_orders_with_signature.titus"
EXPECT = ORDER.with_suffix(".txt")


def cli(*args):
    out, err = StringIO(), StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        status = main(list(map(str, args)))
    return status, out.getvalue(), err.getvalue()


class Checks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.path = self.folder / "program.titus"

    def test_check_does_not_emit_or_run(self):
        with patch("titus.c11.render", side_effect=AssertionError):
            self.path.write_text('ensure(false,"only at runtime")\n')
            self.assertEqual(cli("check", self.path)[0], 0)
            self.path.write_text('ensure(123,"wrong type")\n')
            self.assertEqual(cli("check", self.path)[0], 1)
            self.assertEqual(cli("check", ORDER)[0], 0)

    def test_sql_in_loop(self):
        source = """allow database ":memory:"
db = database(":memory:")
db sql
  CREATE TABLE events (id INTEGER)
for each i in range(1,6)
  db sql
    INSERT INTO events VALUES ({i})
  rows = db sql
    SELECT id FROM events WHERE id = {i}
  print rows[0].id
"""
        out = StringIO()
        with patch.object(sql, "prepare", wraps=sql.prepare) as prepare, redirect_stdout(out):
            for iteration in (1, 2):
                run(source, self.folder)
                self.assertEqual(prepare.call_count, 3 * iteration)
        self.assertEqual(out.getvalue(), "1\n2\n3\n4\n5\n" * 2)

    def test_assertions_survive_conversion(self):
        source = 'x = 4\nensure(x == 4, "Stock {{A}}")\nprint x\n'
        py = translate(source, "titus", "python")
        rs = translate(py, "python", "rust")
        self.assertIn('ensure(x == 4i64, "Stock {A}")?', rs)
        self.assertEqual(translate(rs, "rust", "python"), py)
        with self.assertRaises(ValueError):
            ensure(False, "rejected")
        for bad in ['ensure(3, "no")', "ensure(true)", "ensure(true, 3)"]:
            with self.assertRaises(TitusError):
                translate(bad, "titus", "python")

    def test_reference(self):
        status, out, err = cli(
            "verify", ORDER, "--expect", EXPECT, "--engines", "bytecode", "python", "roundtrip"
        )
        self.assertEqual((status, err), (0, ""))
        self.assertIn("PASS 4 executions and expected file agree", out)
        self.assertNotIn("1300", out)

    def test_mismatch_and_assertion_failure(self):
        self.path.write_text('print 1\nprint "PRIVATE"\n')
        ref = self.folder / "expect.txt"
        ref.write_text("1\nchanged\n")
        status, out, err = cli("verify", self.path, "--expect", ref, "--engines", "python")
        self.assertEqual(status, 1)
        self.assertIn("output line 2", err)
        self.assertNotIn("PRIVATE", out + err)
        self.path.write_text('ensure(false,"stop")\nprint 1\n')
        status, out, err = cli("verify", self.path, "--engines", "python")
        self.assertEqual(status, 1)
        self.assertIn("titus failed", err)
        self.assertNotIn("PASS", out)

    def test_named_file(self):
        source = COOKBOOK / "05_admin_report.titus"
        status, out, err = cli("verify", source, "--engines", "bytecode", "python", "roundtrip")
        self.assertEqual((status, err), (0, ""))
        self.assertIn("PASS 4", out)
        self.path.write_bytes(source.read_bytes())
        self.assertEqual(cli("verify", self.path, "--engines", "python")[0], 1)
        if os.name == "posix":
            (self.folder / "events.txt").symlink_to(COOKBOOK / "events.txt")
            self.assertEqual(cli("verify", self.path, "--engines", "python")[0], 1)

    def test_no_disk_database_or_network(self):
        for source in [
            'allow database "orders.db"\ndb = database("orders.db")',
            'allow network "example.com"\nprint 1',
            'allow read "../records.txt"\nprint 1',
        ]:
            self.path.write_text(source)
            with patch("titus.verification._execute", side_effect=AssertionError):
                self.assertEqual(cli("verify", self.path)[0], 1)
        self.assertEqual(list(self.folder.iterdir()), [self.path])

    def test_missing_cargo_fails(self):
        self.path.write_text("print 1\n")
        with patch("titus.verification.shutil.which", return_value=None):
            code, out, err = cli("verify", self.path, "--engines", "rust")
        self.assertEqual(code, 1)
        self.assertIn("Cargo", err)
        self.assertNotIn("PASS rust", out)
        self.assertEqual(cli("verify", self.path, "--engines", "python", "python")[0], 1)

    @unittest.skipUnless(host_target() in TARGETS, "local direct target")
    def test_incremental_reuses_only_runtime(self):
        with patch.dict(os.environ, HOME=str(self.folder)):

            def compile_one(value, name):
                self.path.write_text(f"print {value}\n")
                output = self.folder / name
                status, _, diagnostics = cli(
                    "build", self.path, "-o", output, "--backend", "direct", "--incremental"
                )
                self.assertEqual(status, 0, diagnostics)
                self.assertEqual(
                    subprocess.check_output([output], text=True, timeout=10), f"{value}\n"
                )
                return diagnostics

            self.assertIn("Compiled", compile_one(1, "first"))
            self.assertIn("Reused", compile_one(2, "second"))
            cache = self.folder / ".cache/titus-direct-v1"
            (cached,) = cache.iterdir()
            cached.write_bytes(b"broken")
            self.assertIn("Compiled", compile_one(3, "third"))
            with patch.dict(os.environ, CPPFLAGS="-DTITUS_PRIVATE_TEST=1"):
                self.assertIn("Compiled", compile_one(4, "fourth"))
            self.assertEqual(len(list(cache.iterdir())), 2)
            with self.assertRaises(TitusError):
                build_direct(self.path, self.folder / "first", incremental=True)
            cache.chmod(0o755)
            with self.assertRaises(TitusError):
                build_direct(self.path, self.folder / "unsafe", incremental=True)
            self.assertFalse((self.folder / "unsafe").exists())

    def test_incremental_mode_is_explicit(self):
        self.path.write_text("print 1\n")
        for options in [[], ["--backend", "bytecode"], ["--backend", "direct", "-S"]]:
            self.assertEqual(cli("build", self.path, "--incremental", *options)[0], 1)
        self.assertEqual(list(self.folder.iterdir()), [self.path])

    def test_release_metadata(self):
        for name in (
            "contracts/review.json",
            "playground/package.json",
            "playground/package-lock.json",
        ):
            self.assertEqual(
                json.loads((ROOT / name).read_text(encoding="utf-8"))["version"], __version__
            )
        with (ROOT / "titus/port/Cargo.toml").open("rb") as file:
            self.assertEqual(tomllib.load(file)["package"]["version"], __version__)
        for name in (
            "README.md",
            "MANUAL.md",
            "docs/GUIDE_FR.md",
            "install.py",
            "SECURITY.md",
            "playground/studio/index.html",
            "playground/studio/shop.html",
        ):
            self.assertIn(__version__, (ROOT / name).read_text(encoding="utf-8"), name)
