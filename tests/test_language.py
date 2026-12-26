"""Language, permissions, CLI and SQL canaries."""

import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from titus import TitusError, run
from titus.compiler import build, compile_source
from titus.sql import prepare

ROOT = Path(__file__).resolve().parents[1]
DB = 'allow database ":memory:"\ndb = database(":memory:")\ndb sql\n  CREATE TABLE account (id INTEGER, name TEXT)\n'


class Language(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)

    def evaluate(self, source):
        output = StringIO()
        with redirect_stdout(output):
            run(source, self.root)
        return output.getvalue().strip()

    def compare(self, source, expected):
        self.assertEqual(self.evaluate(source), expected)
        f = self.root / "canary.titus"
        f.write_text(source, encoding="utf-8")
        result = subprocess.run([build(f)], capture_output=True, text=True, timeout=15, check=True)
        self.assertEqual(result.stdout.strip(), expected)
        self.assertFalse(result.stderr)

    def test_multilingual(self):
        self.compare(
            'who = "日本 🐕"\nprint "Salut {who} !"\nprint len(who)\nprint "{{who}}"\nprint "a""b"',
            'Salut 日本 🐕 !\n4\n{who}\na"b',
        )

    def test_deep_fields(self):
        self.compare(
            'type V\n  name: text\nx = V("Zoé")\nprint "{x.name}"\nprint [1,2][0]', "Zoé\n1"
        )

    def test_large_sql_integer(self):
        self.compare(
            DB
            + """n = 9007199254740993
name = "O'Neil"
db sql
  INSERT INTO account VALUES ({n}, {name})
rows = db sql
  SELECT id FROM account WHERE name = {name}
print rows[0].id""",
            "9007199254740993",
        )

    def test_sql_literal_and_comment(self):
        self.compare(
            DB
            + """db sql
  INSERT INTO account VALUES (1, 'it''s here')
n = 1
rows = db sql
  SELECT name FROM account /* {ignored} */ WHERE id = {n} -- {ignore}
print rows[0].name""",
            "it's here",
        )

    def test_binds_only(self):
        q = prepare("SELECT name FROM account WHERE id = {u.id} OR name = {name}")
        self.assertEqual(q.text, "SELECT name FROM account WHERE id = ? OR name = ?")
        self.assertEqual(len(q.params), 2)

    def test_sql_policy(self):
        for s in [
            "SELECT '?' FROM account WHERE id = ?",
            'SELECT "{x}" FROM account',
            "SELECT * FROM account WHERE id = {x + 1}",
            "SELECT 1; SELECT 2",
            "ATTACH 'tmp.db' AS tmp",
            "PRAGMA database_list",
            "CREATE TABLE y AS SELECT * FROM account",
            "SELECT 1 /*",
            "SELECT {id",
            "SELECT 1 WHERE id=:id",
        ]:
            with self.subTest(s=s), self.assertRaises(TitusError):
                prepare(s)

    def test_sql_secret(self):
        with self.assertRaisesRegex(TitusError, "SQL values"):
            self.evaluate(
                DB + 'key = secret("hidden")\ndb sql\n  INSERT INTO account VALUES (1,{key})'
            )

    def test_syntax_errors(self):
        for source in [
            "catch error\n  print 1",
            "if true\n\tprint 1",
            '  print "indented"',
            "return 1",
            "x = 0\n  print x",
            "function a(b,b)\n  return b",
            'if true\n  allow key "a.pem"',
            'x = "oops',
            "if true\n    print 1\n  print 2",
            "x = \0",
            "allow database bogus",
            "type T\n  a: text\n  a: number",
            "else\n  print 1",
            "function ()\n  print 1",
            "db sql",
        ]:
            with self.subTest(source=source):
                for engine in [self.evaluate, compile_source]:
                    with self.assertRaisesRegex(TitusError, "line|NUL"):
                        engine(source)

    def test_permissions(self):
        d = self.root / "data"
        d.mkdir()
        (d / "ok.txt").write_text("été\n東京", encoding="utf-8")
        (self.root / "else.txt").write_text("hidden", encoding="utf-8")
        (d / "link").symlink_to(self.root / "else.txt")
        src = 'allow read "data/"\n'
        self.assertEqual(self.evaluate(src + 'print read_lines("data/ok.txt")'), "[été, 東京]")
        for path in ["data/../else.txt", "data/link"]:
            with self.assertRaisesRegex(TitusError, "permission denied"):
                self.evaluate(src + f'print read_lines("{path}")')

    def test_checked_sql_creates_no_files(self):
        compile_source(DB.replace(":memory:", "probe.db"), self.root)
        self.assertFalse(list(self.root.iterdir()))

    def test_no_orphan_connections(self):
        self.evaluate(DB.replace(":memory:", "shop.db"))
        self.assertEqual(
            self.evaluate(
                'allow database "shop.db"\ndb=database("shop.db")\nr=db sql\n  SELECT id FROM account\nprint len(r)'
            ),
            "0",
        )

    def test_control_flow(self):
        self.assertEqual(
            self.evaluate('try\n  print 1 / 0\ncatch err\n  print "caught"\nprint(1, 2)'),
            "caught\n1 2",
        )
        self.compare("if false\n  x = 1\nelse\n  x = 2\nprint x", "2")

    def test_demo(self):
        result = self.evaluate((ROOT / "examples/demo.titus").read_text(encoding="utf-8"))
        self.assertIn("rows leaked: []", result)
        self.assertIn("Blocked:", result)
        self.assertNotIn("sample-token", result)

    def test_protect_user_files(self):
        f = self.root / "p.titus"
        f.write_text("print 123")
        for suffix in [".c", ""]:
            p = f.with_suffix(suffix)
            p.write_text("important")
            with self.assertRaises(TitusError):
                build(f)
            self.assertEqual(p.read_text(), "important")
            p.unlink()
        with self.assertRaises(TitusError):
            build(f, f)

    def test_cli_error(self):
        f = self.root / "p.titus"
        f.write_text("x = 1\nprint unknown")
        result = subprocess.run(
            [sys.executable, "-m", "titus", f],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("line 2", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_mask_and_total(self):
        self.compare(
            'items = [5, 6, 9]\ntoken=secret("hidden")\nprint(sum(items),token)', "20 <secret>"
        )

    def test_list_alias_types(self):
        with self.assertRaises(TitusError):
            compile_source('a=[]\nb=[]\nc=a\na=b\nappend(c,"x")\nappend(b,1)')

    def test_existing_database_schema_drift(self):
        import sqlite3
        from contextlib import closing

        with closing(sqlite3.connect(self.root / "shop.db")) as con:
            con.execute("CREATE TABLE account (id INTEGER, nickname TEXT)")
        f = self.root / "schema.titus"
        f.write_text(
            DB.replace(":memory:", "shop.db").replace("CREATE TABLE", "CREATE TABLE IF NOT EXISTS")
            + "rows=db sql\n  SELECT * FROM account\nprint len(rows)"
        )
        result = subprocess.run([build(f)], capture_output=True, check=False, text=True, timeout=10)
        self.assertEqual(result.returncode, 1)
        self.assertIn("schema changed", result.stderr)

    def test_reset_after_failed_build(self):
        import os
        from unittest.mock import patch

        f = self.root / "example.titus"
        f.write_text("print 9")
        output = Path(build(f))
        before = output.read_bytes()
        f.write_text("print 12")
        with patch.dict(os.environ, {"CC": "false"}), self.assertRaises(TitusError):
            build(f)
        self.assertEqual(output.read_bytes(), before)
