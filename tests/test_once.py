"""Language contract, native equivalence and persistent replay across backend changes."""

import sqlite3
import subprocess
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from io import StringIO
from pathlib import Path

from titus import TitusError, run
from titus.compiler import build, compile_source
from titus.demos import APPS
from titus.syntax import blocks

HEADER = """allow database "orders.db"
db = database("orders.db")
db sql
  CREATE TABLE IF NOT EXISTS jobs (name TEXT, cost INTEGER)
"""
EFFECT = """name = "東京, été"
cost = 70
status = once(db, "tenant/1", "x")
  db sql
    INSERT INTO jobs VALUES ({name}, {cost})
print status
"""
SCAN = """rows = db sql
  SELECT name FROM jobs
print len(rows)
"""


class Once(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = self.root / "orders.db"

    def interpreted(self, source):
        output = StringIO()
        with redirect_stdout(output):
            run(source, self.root)
        return output.getvalue().strip()

    def native(self, source, ok=True):
        file = self.root / "check.titus"
        file.write_text(source, encoding="utf-8")
        p = subprocess.run([build(file)], cwd=self.root, capture_output=True, text=True, timeout=10)
        self.assertEqual(p.returncode, 0 if ok else 1, p.stderr)
        return (p.stdout if ok else p.stderr).strip()

    def test_examples(self):
        cases = {
            "budget": ("Coût des tâches = 210", "Coût des tâches = 70"),
            "stock": ("Stock restant = 4", "Stock restant = 8"),
            "agent": ("Actions en attente = 3", "Actions en attente = 1"),
            "status": ("État final = En transit", "État final = Livré"),
            "outbox": ("Colis sans envoi = 1", "Colis sans envoi = 0"),
        }
        for case, expected in cases.items():
            for step, want in zip(("before", "main"), expected, strict=True):
                with self.subTest(case=case, step=step):
                    source = (APPS / case / (step + ".titus")).read_text(encoding="utf-8")
                    actual = self.interpreted(source)
                    self.assertIn(want, actual.splitlines())
                    self.assertEqual(self.native(source), actual)

    def test_retry_native_then_interpreter(self):
        source = HEADER + EFFECT + SCAN
        self.assertEqual(self.native(source), "applied\n1")
        self.assertEqual(self.interpreted(source), "replay\n1")

    def test_retry_interpreter_then_native(self):
        source = HEADER + EFFECT.replace("70", "-27") + SCAN
        self.assertEqual(self.interpreted(source), "applied\n1")
        self.assertEqual(self.native(source), "replay\n1")

    def test_changed_request_rejected_without_leak(self):
        self.interpreted(HEADER + EFFECT)
        for replacement in ["71", '"70"']:
            changed = HEADER + EFFECT.replace("70", replacement)
            with self.assertRaisesRegex(TitusError, "once conflict"):
                self.interpreted(changed)
            error = self.native(changed, False)
            self.assertIn("once conflict", error)
            self.assertNotIn("東京", error)
        self.assertEqual(self.interpreted(HEADER + SCAN), "1")

    def test_changed_sql_rejected(self):
        self.interpreted(HEADER + EFFECT)
        with self.assertRaisesRegex(TitusError, "once conflict"):
            self.interpreted(HEADER + EFFECT.replace("VALUES", "values"))

    def test_distinct_scopes(self):
        source = HEADER + EFFECT + EFFECT.replace("tenant/1", "tenant/2") + SCAN
        self.assertEqual(self.interpreted(source), "applied\napplied\n2")
        self.assertEqual(self.native(source), "replay\nreplay\n2")

    def test_zero_on_second_write_rolls_back_and_releases_id(self):
        source = (
            HEADER
            + EFFECT.replace(
                "print status", "  db sql\n    DELETE FROM jobs WHERE cost = 71\nprint status"
            )
            + SCAN
        )
        for engine in (self.interpreted, self.native):
            self.assertEqual(engine(source), "rejected\n0")
        self.assertEqual(self.interpreted(HEADER + EFFECT + SCAN), "applied\n1")

    def test_assignment_optional_strict_mode(self):
        source = (
            HEADER
            + """once(db,"team","job")
  db sql
    UPDATE jobs SET cost=5
"""
        )
        with self.assertRaisesRegex(TitusError, "one affected row"):
            self.interpreted(source)
        self.assertIn("one affected row", self.native(source, False))

    def test_multiple_rows_always_rollback(self):
        self.interpreted(HEADER + EFFECT + EFFECT.replace("tenant/1", "tenant/2"))
        source = (
            HEADER
            + """status = once(db,"team","job")
  db sql
    DELETE FROM jobs
"""
        )
        with self.assertRaisesRegex(TitusError, "one affected row"):
            self.interpreted(source)
        self.assertIn("one affected row", self.native(source, False))
        self.assertEqual(self.interpreted(HEADER + SCAN), "2")

    def test_constraint_violation_rolls_back_first_write(self):
        source = HEADER.replace("name TEXT", "name TEXT UNIQUE") + EFFECT.replace(
            "print status", "  db sql\n    INSERT INTO jobs VALUES ({name}, {cost})"
        )
        with self.assertRaisesRegex(TitusError, "UNIQUE"):
            self.interpreted(source)
        self.assertIn("UNIQUE", self.native(source, False))
        self.assertEqual(self.interpreted(HEADER + EFFECT + SCAN), "applied\n1")

    def test_rejects_non_sql_or_second_connection(self):
        for op in (
            "print 1",
            "other sql\n    INSERT INTO jobs VALUES(1,2)",
            "db sql\n    DROP TABLE jobs",
            "db sql\n    SELECT * FROM jobs",
            'write_text("a","b")',
            "db sql\n    INSERT INTO jobs VALUES(1,2); DELETE FROM jobs",
            'once(db, "x", "y")\n    db sql\n      DELETE FROM jobs',
        ):
            source = HEADER + 'once(db,"a","b")\n  ' + op
            with self.subTest(op=op), self.assertRaises(TitusError):
                blocks(source)
        self.assertFalse(self.db.exists())

    def test_bad_arguments(self):
        for args in ('db,"test"', 'database("orders.db"),"t","b"', 'db,"t",2', 'db,"t",text(2)'):
            with self.subTest(args=args), self.assertRaises(TitusError):
                compile_source(HEADER + f"once({args})\n  db sql\n    DELETE FROM jobs")
        for value in ("", "é" * 129):
            source = HEADER + EFFECT.replace("tenant/1", value)
            with self.assertRaisesRegex(TitusError, "1..256"):
                self.interpreted(source)
            self.assertIn("1..256", self.native(source, False))
        self.assertEqual(
            self.interpreted(HEADER + EFFECT.replace("tenant/1", "é" * 128)), "applied"
        )

    def test_decimal_binding_rejected(self):
        with self.assertRaisesRegex(TitusError, "integers and text"):
            self.interpreted(HEADER + EFFECT.replace("70", "70.1"))

    def test_internal_table_reserved(self):
        self.interpreted(HEADER + EFFECT)
        for stmt in (
            "DELETE FROM __TITUS_once_v1",
            "DROP TABLE main.__titus_once_v1",
            "SELECT * FROM __titus_once_v1",
        ):
            with self.subTest(stmt=stmt), self.assertRaises(TitusError):
                self.interpreted(HEADER + "db sql\n  " + stmt)
        with closing(sqlite3.connect(self.db)) as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM __titus_once_v1").fetchone(), (1,))
        self.assertEqual(self.interpreted(HEADER + EFFECT), "replay")

    def test_legacy_named_function(self):
        source = "function once(n)\n  return n + 1\nresult = once(4)\nprint result"
        self.assertEqual(self.interpreted(source), "5")
        self.assertEqual(self.native(source), "5")

    def test_integer_zero_matches_native_without_changing_decimal_scale(self):
        source = "print text(0 * -1)"
        self.assertEqual(self.interpreted(source), "0")
        self.assertEqual(self.native(source), "0")
        self.assertEqual(self.interpreted('print text(number("-0.00"))'), "-0.00")
