"""Portable examples, new CLI paths and the two native SQL backends."""

import ast
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from titus import TitusError, run
from titus.compiler import build
from titus.convert import convert, translate
from titus.direct import build_direct
from titus.portable import Access, once, sql, statement

ROOT = Path(__file__).resolve().parents[1]
COOKBOOK = ROOT / "examples/quickstart"


def output(src, base=COOKBOOK):
    buf = StringIO()
    with redirect_stdout(buf):
        run(src, base)
    return buf.getvalue()


def cli(*args, src=""):
    return subprocess.run(
        [sys.executable, "-m", "titus", *args],
        cwd=ROOT,
        input=src,
        encoding="utf-8",
        capture_output=True,
        timeout=40,
    )


class Portability(unittest.TestCase):
    def test_examples(self):
        programs = sorted(COOKBOOK.glob("*.titus"))
        expected = [
            "True\nFalse\n",
            "True\n",
            "Carnet d'été\n650\n",
            "1\napplied\n2\nreplay\n3\nreplay\n8\n1\n1300\n",
            "True\nFalse\n",
        ]
        self.assertEqual(len(programs), len(expected))
        for path, want in zip(programs, expected, strict=True):
            with self.subTest(path=path):
                code = path.read_text(encoding="utf-8")
                py = path.with_suffix(".py").read_text(encoding="utf-8")
                rs = path.with_suffix(".rs").read_text(encoding="utf-8")
                self.assertEqual(translate(code, "titus", "python"), py)
                self.assertEqual(translate(code, "titus", "rust"), rs)
                self.assertEqual(translate(py, "python", "rust"), rs)
                self.assertEqual(translate(rs, "rust", "python"), py)
                ast.parse(py)
                self.assertEqual(output(code), want)
                for text, lang in [(py, "python"), (rs, "rust")]:
                    self.assertEqual(output(translate(text, lang, "titus")), want)

    def test_sold_out(self):
        src = (COOKBOOK / "04_orders_with_signature.titus").read_text(encoding="utf-8")
        src = src.replace("quantity = 2", "quantity = 11")
        expected = "1\nrejected\n2\nrejected\n3\nrejected\n10\n0\n0\n"
        self.assertEqual(output(src), expected)
        for lang in ["python", "rust"]:
            self.assertEqual(
                output(translate(translate(src, "titus", lang), lang, "titus")), expected
            )

    def test_edits_from_rust(self):
        src = (COOKBOOK / "03_simple_shop.rs").read_text(encoding="utf-8")
        new = src.replace("650i64", "680i64")
        self.assertEqual(output(translate(new, "rust", "titus")), "Carnet d'été\n680\n")
        with self.assertRaises(TitusError):
            translate(src.replace("&label", "label"), "rust", "titus")

    def test_ordinary_sources(self):
        for lang, text in [
            (
                "python",
                'price = 650\nfor qty in range(1, 4):\n    if qty < 3:\n        print(qty * price)\n    else:\n        print("end")\n',
            ),
            (
                "rust",
                'fn main(){ let price = 650; // unit price\nfor qty in 1..4 {if qty < 3 {println!("{}",qty * price);} else {println!("end");}}}',
            ),
        ]:
            with self.subTest(lang=lang):
                self.assertEqual(output(translate(text, lang, "titus")), "650\n1300\nend\n")
        t = translate('print("Prix {tax} 東京")', "python", "titus")
        self.assertEqual(output(t), "Prix {tax} 東京\n")
        self.assertEqual(
            output(translate(translate(t, "titus", "rust"), "rust", "titus")), output(t)
        )

    def test_non_portable(self):
        for lang, src in [
            ("python", "import os\nprint(2)"),
            ("python", "print(10 / 2)"),
            ("python", "print(signing_keys())"),
            ("python", 'open("a","w")'),
            ("python", "for i in [1,2]:\n    print(i)"),
            ("rust", 'fn main(){ let mut x = 1; println!("{x}");}'),
            ("rust", 'fn main(){ println!("{}", true); }'),
            ("rust", "fn main(){unsafe { x(); }}"),
            ("titus", 'db = database(":memory:")'),
            ("titus", 'allow database "orders.db"\ndb = database("orders.db")'),
            ("titus", 'allow read "../data"\nprint file_sha256("../data")'),
            ("titus", 'allow network "http://localhost"\nprint 1'),
            ("titus", "a=signing_keys()\nprint a.private"),
            ("titus", "n=1\nn=2\nprint n"),
            ("titus", "print 9223372036854775808"),
            ("titus", 's = "abc"\nprint "{s}"'),
            (
                "titus",
                'allow database ":memory:"\ndb=database(":memory:")\nrows=db sql\n  SELECT request FROM __titus_once_v1',
            ),
        ]:
            with self.subTest(lang=lang, src=src), self.assertRaises(TitusError):
                translate(src, lang, "rust" if lang != "rust" else "python")

    def test_no_execution_or_output_on_error(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "input.py"
            test = Path(d) / "marker"
            src.write_text(f'open({str(test)!r}, "w")\n')
            res = cli("convert", src, "--to", "rust", "--project", Path(d) / "other")
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("line 1", res.stderr)
            self.assertEqual(list(Path(d).iterdir()), [src])
            src.write_text("print(2)\n")
            target = test.with_suffix(".rs")
            target.write_text("original")
            with self.assertRaises(FileExistsError):
                convert(src, "rust", output=target)
            self.assertEqual(target.read_text(), "original")
            with self.assertRaises(TitusError):
                convert(src, "rust", project=d)

    def test_project_assets(self):
        with tempfile.TemporaryDirectory() as d:
            src = COOKBOOK / "05_admin_report.titus"
            for target, asset in [("python", "titus/portable.py"), ("rust", "src/lib.rs")]:
                dest = Path(d) / target
                main = convert(src, target, project=dest)
                self.assertTrue(Path(main).is_file())
                self.assertTrue((dest / asset).is_file())
                self.assertTrue((dest / "LICENSE-TITUS").is_file())
                self.assertFalse((dest / "events.txt").exists())

    def test_atomic_portable_writes(self):
        a = Access(__file__)
        self.addCleanup(a.close)
        a.allow("database", ":memory:")
        con = a.database(":memory:")
        sql(con, "CREATE TABLE x (v INTEGER)", [])
        sql(con, "INSERT INTO x VALUES (10)", [])
        dec = statement("UPDATE x SET v=v-?", [2])
        skip = statement("DELETE FROM x WHERE v=?", [20])
        self.assertEqual(once(con, "s", "id", [dec, skip], True), "rejected")
        self.assertEqual(once(con, "s", "id", [dec], True), "applied")
        self.assertEqual(once(con, "s", "id", [dec], True), "replay")
        self.assertEqual(once(con, "s", "id ", [dec], True), "applied")
        with self.assertRaises(TitusError):
            once(con, "s", "id", [skip], True)
        with self.assertRaises(sqlite3.DatabaseError):
            sql(con, "SELECT request FROM __titus_once_v1", [])
        self.assertEqual(sql(con, "SELECT v FROM x", []), [{"v": 6}])


class QuickStart(unittest.TestCase):
    def test_web_shop(self):
        p = cli("demo", "shop")
        self.assertEqual((p.returncode, p.stderr), (0, ""))
        for expected in [
            "applied\nreplay\nreplay\n",
            "(403)",
            "(409)",
            "1 order • 1300 cents • 8 notebooks left",
        ]:
            self.assertIn(expected, p.stdout)

    def test_readme(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        file_example = readme.split("titus run - <<'TITUS'\n", 1)[1].split("\nTITUS\n", 1)[0]
        self.assertEqual(cli("run", "-", src=file_example).stdout, "True\n")
        blocks = readme.split("## Move between")[0].split("```titus\n")[1:]
        self.assertEqual(len(blocks), 3)
        for block, expected in zip(
            blocks, ["applied\nreplay\nreplay\n8\n", "True\n", "650\n"], strict=True
        ):
            p = cli("run", "-", src=block.split("```", 1)[0])
            self.assertEqual((p.stdout, p.returncode, p.stderr), (expected, 0, ""))

    def test_native_sql_bindings(self):
        src = """allow database ":memory:"
allow database "more.db"
a=database(":memory:")
b=database("more.db")
a sql
  CREATE TABLE IF NOT EXISTS items (id INTEGER, label TEXT)
b sql
  CREATE TABLE IF NOT EXISTS items (id INTEGER, label TEXT)
for each i in range(0,20)
  name="O'Neil 東京 {i}"
  a sql
    INSERT INTO items VALUES ({i},{name})
  j=i+100
  b sql
    INSERT INTO items VALUES ({j},{name})
"""
        for i in range(36):
            src += f"a sql\n  UPDATE items SET id=id+1 WHERE id={400 + i}\n"
        src += """a sql
  DELETE FROM items WHERE id<19
x=a sql
  SELECT id, label FROM items
y=b sql
  SELECT id, label FROM items WHERE id=116
print len(x)
print x[0].id
print x[0].label
print y[0].id
print y[0].label
"""
        for builder in (build, build_direct):
            with self.subTest(engine=builder.__name__), tempfile.TemporaryDirectory() as path:
                p = Path(path) / "cache.titus"
                p.write_text(src, encoding="utf-8")
                res = subprocess.run(
                    [builder(p)], cwd=path, capture_output=True, encoding="utf-8", timeout=10
                )
                self.assertEqual(
                    (res.returncode, res.stderr, res.stdout),
                    (0, "", "1\n19\nO'Neil 東京 19\n116\nO'Neil 東京 16\n"),
                )
