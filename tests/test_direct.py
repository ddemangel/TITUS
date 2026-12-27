"""The application compiler emits native instructions without generating C source."""

import os
import secrets
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from titus import TitusError
from titus.compiler import build, compile_source
from titus.direct import assembly, build_direct
from titus.targets import TARGETS, host_target

ROOT = Path(__file__).resolve().parents[1]
SQL = """allow database "orders.db"
db = database("orders.db")
db sql
  CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY, label TEXT)
"""


class Assembly(unittest.TestCase):
    def test_all_targets_without_c_or_external_tools(self):
        src = (ROOT / "examples/math.titus").read_text(encoding="utf-8")
        with (
            patch("titus.c11.render", side_effect=AssertionError),
            patch("subprocess.run", side_effect=AssertionError),
        ):
            for target in TARGETS:
                with self.subTest(target=target):
                    text, features = assembly(src, target=target)
                    self.assertEqual(features, set())
                    self.assertIn("titus_entry:", text)
                    self.assertIn("titus_f0_fib", text)
                    self.assertIn("adds x0" if target.endswith("arm64") else "addq %r10", text)
                    self.assertIn(
                        ".globl _titus_entry" if target.startswith("macos") else ".note.GNU-stack",
                        text,
                    )
                    self.assertEqual(text, assembly(src, target=target)[0])

    def test_static_rejections_identical(self):
        for source in [
            'db=database("no.db")',
            "if true\n  a=1\nprint a",
            "print 1 / 2",
            "x=1\nx=true",
            'allow network "example.org"',
            "print 9223372036854775808",
            SQL + "db sql\n  SELECT missing FROM orders",
        ]:
            with self.subTest(source=source):
                with self.assertRaises(TitusError) as old:
                    compile_source(source)
                with self.assertRaises(TitusError) as direct:
                    assembly(source, target="linux-x86_64")
                self.assertEqual(str(old.exception), str(direct.exception))

    def test_literal_bytes_only(self):
        code, _ = assembly('print "é 東京 ; .globl external_name"', target="linux-arm64")
        self.assertNotIn("external_name", code)
        self.assertIn(".byte 195, 169", code)

    def test_unknown_target(self):
        with self.assertRaisesRegex(TitusError, "unsupported direct target"):
            assembly("print 1", target="unknown")

    def test_cross_output_does_not_run_program(self):
        with tempfile.TemporaryDirectory() as w:
            p = Path(w) / "orders.titus"
            p.write_text(SQL, encoding="utf-8")
            with patch.dict(os.environ, {"CC": "missing-cc"}):
                result = Path(build_direct(p, emit_asm=True, target="macos-arm64"))
            self.assertEqual(result, p.with_suffix(".s"))
            self.assertIn("_tt_sql_prepare", result.read_text())
            self.assertFalse((p.parent / "orders.db").exists())
            with self.assertRaises(TitusError):
                build_direct(p, target="linux-arm64")

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as w:
            p = Path(w) / "a.titus"
            p.write_text("print 1")
            out = p.with_suffix(".s")
            out.write_text("original")
            link = p.with_suffix(".link")
            link.symlink_to(p)
            for dst in (p, link, out):
                with self.assertRaises(TitusError):
                    build_direct(p, dst, emit_asm=True, target="linux-x86_64")
            self.assertEqual(out.read_text(), "original")
            self.assertEqual(p.read_text(), "print 1")


@unittest.skipUnless(host_target() in TARGETS, "unsupported native assembly target")
class Direct(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="TITUS direct ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = {**os.environ, "TITUS_KEY_PASSWORD": secrets.token_hex(32)}
        self.count = 0

    def execute(self, source, rc=0, compiler=build_direct):
        self.count += 1
        src = self.root / f"p{self.count}.titus"
        src.write_text(source, encoding="utf-8")
        path = compiler(src)
        if compiler == build_direct:
            self.assertFalse(src.with_suffix(".c").exists())
        src.unlink()
        env = {**self.env, "PATH": "", "PYTHONHOME": str(self.root / "missing")}
        result = subprocess.run(
            [path], cwd=self.root, capture_output=True, env=env, text=True, timeout=20
        )
        self.assertEqual(result.returncode, rc, result.stderr)
        if rc == 0:
            self.assertEqual(result.stderr, "")
        return (result.stderr if rc else result.stdout).strip()

    def test_function_and_nested_control_flow(self):
        result = self.execute("""function side()
  print "unexpected"
  return true
function count(n)
  if n == 0
    return 0
  return count(n-1) + 1
for each k in range(0, 3)
  if k == 1
    if true or side()
      print count(7)
    else
      print 0
  else
    print false and side()
print sum(range(-3, 5))""")
        self.assertEqual(result, "False\n7\nFalse\n4")

    def test_large_argument_vector_and_aliases(self):
        self.assertEqual(
            self.execute("""function append_name(s, a, b, c, d, e, f, g, h, out)
  append(out, s + text(a+b+c+d+e+f+g+h))
  return out
items=[]
alias=items
print append_name("été",1,2,3,4,5,6,7,8,items)
print alias
print("東京",len("😀é"),secret("secret"))"""),
            "[été36]\n[été36]\n東京 2 <secret>",
        )

    def test_checked_arithmetic(self):
        for expr in (
            "9223372036854775807 + 1",
            "-9223372036854775807 - 2",
            "4611686018427387904 * 2",
        ):
            with self.subTest(expr=expr):
                self.assertIn("line 2: number too large", self.execute("print 0\nprint " + expr, 1))
        self.assertEqual(self.execute("print -9223372036854775807 - 1"), "-9223372036854775808")

    def test_return_line_restoration(self):
        code = """function ok(n)
  return n
ensure(ok(0)==1,"stopped")"""
        self.assertIn("line 3: stopped", self.execute(code, 1))

    def test_index_and_recursion_diagnostics(self):
        self.assertIn("index out of range", self.execute("items=[1]\nprint items[-1]", 1))
        source = "function f(n)\n  if n == 0\n    return 0\n  return f(n)\nprint f(1)"
        self.assertIn("too much recursion", self.execute(source, 1))

    def test_lists_and_record_lifetime(self):
        self.assertEqual(
            self.execute("""type Row
  name: text
  count: number
  tags: list of text
row=Row("Zoé",0,[])
for each i in range(0,200)
  row.count = row.count + 1
  row.name = row.name + "x"
  append(row.tags, row.name)
  row.tags = row.tags
print(row.count,len(row.tags),len(row.tags[199]))"""),
            "200 200 203",
        )

    def test_sql_bindings_and_shape(self):
        src = (
            SQL
            + """label="O'Neil 東京"
db sql
  INSERT INTO orders (id,label) VALUES (9,{label})
rows = db sql
  SELECT * FROM orders WHERE label={label}
print rows[0].label"""
        )
        self.assertEqual(self.execute(src), "O'Neil 東京")
        with closing(sqlite3.connect(self.root / "orders.db")) as db:
            db.execute("ALTER TABLE orders ADD COLUMN extra TEXT")
        self.assertIn("schema changed", self.execute(SQL + "db sql\n  SELECT * FROM orders", 1))

    def test_once_interoperability_and_rollback(self):
        source = (
            SQL
            + """label="test"
outcome=once(db,"team","1")
  db sql
    INSERT INTO orders VALUES (1,{label})
print outcome"""
        )
        self.assertEqual(self.execute(source), "applied")
        self.assertEqual(self.execute(source, compiler=build), "replay")
        conflict = source.replace('label="test"', 'label="change"')
        self.assertIn("once conflict", self.execute(conflict, 1))
        rejected = (
            SQL
            + """outcome=once(db,"team","2")
  db sql
    INSERT INTO orders VALUES (2,'new')
  db sql
    UPDATE orders SET label='x' WHERE id=99
print outcome"""
        )
        self.assertEqual(self.execute(rejected), "rejected")
        with closing(sqlite3.connect(self.root / "orders.db")) as db:
            self.assertEqual(db.execute("SELECT id,label FROM orders").fetchall(), [(1, "test")])
            self.assertEqual(db.execute("SELECT count(*) FROM __titus_once_v1").fetchone(), (1,))

    def test_signed_and_encrypted_sql(self):
        expected = "Order 42 / 2 notebooks\nModified envelope accepted:\nFalse"
        self.assertEqual(
            self.execute((ROOT / "examples/orders.titus").read_text(encoding="utf-8")), expected
        )

    def test_persistent_keys(self):
        for name, compiler, expected in [
            ("save", build_direct, "Saved encrypted keys"),
            ("load", build, "True"),
            ("load", build_direct, "True"),
        ]:
            code = (ROOT / f"examples/{name}.titus").read_text(encoding="utf-8")
            self.assertEqual(self.execute(code, compiler=compiler), expected)

    def test_no_fallback_on_assembler_failure(self):
        source = self.root / "file.titus"
        source.write_text("print 42")
        with (
            patch.dict(os.environ, {"CC": "false"}),
            self.assertRaisesRegex(TitusError, "assembly failed"),
        ):
            build_direct(source)
        self.assertEqual(list(self.root.iterdir()), [source])

    def test_cli_builds_can_coexist(self):
        src = self.root / "sample.titus"
        src.write_text("print 42")
        for extra in ([], ["--backend", "direct"], ["-S"]):
            result = subprocess.run(
                [sys.executable, str(ROOT / "titusc.py"), *extra, src],
                capture_output=True,
                timeout=30,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
        for suffix in ("", ".direct", ".c", ".s"):
            self.assertTrue(src.with_suffix(suffix).is_file())
