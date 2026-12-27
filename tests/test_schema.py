"""Check the read-only CLI option and maintain existing SQL and CSV behavior."""

import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from titus import TitusError
from titus.demos import APPS, create
from titus.schema import check_against

ROOT = Path(__file__).resolve().parents[1]
HEADER = """allow database "live.db"
db = database("live.db")
"""
TABLE = "CREATE TABLE IF NOT EXISTS customers (id INTEGER PRIMARY KEY, delivery TEXT, billing TEXT)"
PROGRAM = (
    HEADER + "db sql\n  " + TABLE + '\nprint "MUST NOT RUN"\ndb sql\n  DELETE FROM customers\n'
)


@unittest.skipIf(sqlite3.sqlite_version_info < (3, 37, 0), "--against requires SQLite 3.37+")
class Layout(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.root / "workflow.titus"
        self.snap = self.root / "copie #1 ? 東京.db"
        self.file.write_text(PROGRAM, encoding="utf-8")

    def snapshot(self, definition=TABLE):
        with closing(sqlite3.connect(self.snap)) as db:
            db.executescript(definition)

    def cli(self, *args, ok=True):
        p = subprocess.run(
            [sys.executable, "-m", "titus", *args],
            cwd=ROOT,
            check=False,
            text=True,
            capture_output=True,
            timeout=20,
        )
        self.assertEqual(p.returncode, 0 if ok else 1, (p.stdout, p.stderr))
        self.assertNotIn("Traceback", p.stderr)
        self.assertNotIn("MUST NOT RUN", p.stdout)
        return p.stdout if ok else p.stderr

    def test_existing_check_unchanged(self):
        self.assertEqual(self.cli("check", self.file), "TITUS native check passed\n")
        self.assertEqual(list(self.root.iterdir()), [self.file])

    def test_readonly_success_and_no_launch(self):
        self.snapshot(
            TABLE
            + "; INSERT INTO customers VALUES(1,'NOT_FOR_LOGS','test'); CREATE TABLE extra(a TEXT);"
        )
        contents = self.snap.read_bytes()
        files = set(self.root.iterdir())
        out = self.cli("check", self.file, "--against", self.snap)
        self.assertIn("layout matched: 1", out)
        self.assertNotIn("NOT_FOR_LOGS", out)
        self.assertEqual(set(self.root.iterdir()), files)
        self.assertEqual(self.snap.read_bytes(), contents)
        self.assertFalse((self.root / "live.db").exists())

    def test_swapped_text_columns_are_reported(self):
        self.snapshot(TABLE.replace("delivery TEXT, billing TEXT", "billing TEXT, delivery TEXT"))
        self.assertIn("passed", self.cli("check", self.file))
        before = self.snap.read_bytes()
        msg = self.cli("check", "--against", self.snap, self.file, ok=False)
        self.assertIn(
            'line 3: schema mismatch in "customers": column 2: expected "delivery", found "billing"',
            msg,
        )
        self.assertEqual(before, self.snap.read_bytes())

    def test_contract_differences(self):
        for ddl, hint in [
            ("CREATE TABLE other (x INT)", "missing ordinary"),
            ("CREATE VIEW customers AS SELECT 1 AS id", "missing ordinary"),
            (TABLE.replace("billing TEXT", "billing INTEGER"), "type differs"),
            (TABLE.replace("billing TEXT", "billing TEXT NOT NULL"), "NOT NULL differs"),
            (TABLE.replace("PRIMARY KEY", ""), "primary key position differs"),
            (TABLE.replace(", billing TEXT", ""), "expected 3 columns"),
            (TABLE + " STRICT", "STRICT"),
            (TABLE + " WITHOUT ROWID", "WITHOUT ROWID"),
            (
                TABLE.replace("billing TEXT", "billing TEXT GENERATED ALWAYS AS (delivery)"),
                "generated or hidden flag",
            ),
        ]:
            with self.subTest(ddl=ddl):
                self.snap.unlink(missing_ok=True)
                self.snapshot(ddl)
                with self.assertRaisesRegex(TitusError, hint):
                    check_against(PROGRAM, self.root, self.snap)

    def test_default_values_not_printed(self):
        self.snapshot(TABLE.replace("delivery TEXT", "delivery TEXT DEFAULT 'DO_NOT_DISPLAY'"))
        msg = self.cli("check", self.file, "--against", self.snap, ok=False)
        self.assertIn("default differs", msg)
        self.assertNotIn("DO_NOT_DISPLAY", msg)

    def test_missing_empty_invalid_and_incomplete(self):
        with self.assertRaises(TitusError):
            check_against(PROGRAM, self.root, self.snap)
        self.assertFalse(self.snap.exists())
        for data in (b"", b"not a database"):
            self.snap.write_bytes(data)
            with self.assertRaises(TitusError):
                check_against(PROGRAM, self.root, self.snap)
            self.assertEqual(self.snap.read_bytes(), data)
        self.snap.unlink()
        self.snapshot()
        for suffix in ("-wal", "-shm", "-journal"):
            side = Path(str(self.snap) + suffix)
            side.write_bytes(b"test")
            with self.assertRaisesRegex(TitusError, "closed backup"):
                check_against(PROGRAM, self.root, self.snap)
            self.assertEqual(side.read_bytes(), b"test")
            side.unlink()

    def test_ambiguous_scope_rejected(self):
        self.snapshot()
        with self.assertRaisesRegex(TitusError, "one literal database"):
            check_against(PROGRAM + '\nother=database("other.db")', self.root, self.snap)
        with self.assertRaisesRegex(TitusError, "needs CREATE"):
            check_against(HEADER, self.root, self.snap)
        with self.assertRaisesRegex(TitusError, "conflicting declarations"):
            check_against(
                PROGRAM + "db sql\n  " + TABLE.replace("billing", "last"), self.root, self.snap
            )

    def test_parentheses_do_not_hide_a_second_target(self):
        self.snapshot()
        src = PROGRAM.replace('database("live.db")', 'database((("live.db")))')
        self.file.write_text(src, encoding="utf-8")
        self.assertIn("layout matched", self.cli("check", self.file, "--against", self.snap))
        multiple = 'allow database "other.db"\n' + src + 'other = database(("other.db"))\n'
        self.file.write_text(multiple, encoding="utf-8")
        self.assertIn("native check passed", self.cli("check", self.file))
        msg = self.cli("check", self.file, "--against", self.snap, ok=False)
        self.assertIn("exactly one literal database target", msg)
        self.assertFalse((self.root / "other.db").exists())
        self.assertFalse((self.root / "live.db").exists())

    def test_multiple_tables_and_quoted_names(self):
        ddl = 'CREATE TABLE "a b" (x TEXT)'
        src = PROGRAM + "db sql\n  " + ddl
        self.snapshot(TABLE + "; " + ddl)
        self.assertEqual(check_against(src, self.root, self.snap), 2)

    def test_schema_demo(self):
        out = self.cli("demo", "schema")
        for marker in ("schema mismatch", "Livraison = Paris", "Livraison = Nice"):
            self.assertIn(marker, out)

    def test_database_import_with_reordered_columns(self):
        p = self.root / "csv"
        create("database", p)
        with closing(sqlite3.connect(p / "stock.db")) as db:
            db.execute(
                "CREATE TABLE items (id INTEGER PRIMARY KEY, quantity INTEGER NOT NULL, name TEXT NOT NULL)"
            )
        self.cli(p / "import.titus")
        result = self.cli(p / "list.titus")
        self.assertIn("東京 × 1", result)
        self.assertIn("O'Neil × 4", result)

    def test_disposable_fixture_compatibility(self):
        create("schema", self.root / "project")
        case = self.root / "project"
        self.cli(case / "setup.titus")
        source = case / "main.titus"
        original = (case / "orders.db").read_bytes()
        self.cli("check", source, "--against", case / "orders.db")
        self.assertEqual((case / "orders.db").read_bytes(), original)
        self.assertEqual(source.read_bytes(), (APPS / "schema/main.titus").read_bytes())
        self.assertIn("Livraison = Nice", self.cli(source))
