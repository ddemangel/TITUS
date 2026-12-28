import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from titus import TitusError
from titus.compiler import build, compile_source

ROOT = Path(__file__).resolve().parents[1]


def example(name):
    return (ROOT / "examples" / name).read_text(encoding="utf-8")


def native(src):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "p.titus"
        p.write_text(src, encoding="utf-8")
        r = subprocess.run([build(p)], capture_output=True, text=True, timeout=20, check=False)
        # Keep databases from different executions isolated.
        q = Path(d) / "reference" / "p.titus"
        q.parent.mkdir()
        q.write_text(src, encoding="utf-8")
        i = subprocess.run(
            [sys.executable, str(ROOT / "titus.py"), q],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        return r, i


class Tests(unittest.TestCase):
    def test_same_as_interpreter(self):
        r, i = native(example("math.titus"))
        self.assertEqual(r.stdout, i.stdout)
        self.assertIn("6765", r.stdout)

    def test_order_and_short_circuit(self):
        r, i = native(
            "function f(x)\n  print x\n  return x\ny = f(1) + f(2)\nb = false and f(3) == 3\nprint b\n"
        )
        self.assertEqual(r.stdout, i.stdout)

    def test_overflow(self):
        r, _ = native("x = 9223372036854775807\nprint x + 1")
        self.assertIn("too large", r.stderr)

    def test_recursion(self):
        r, _ = native("function f(x)\n  if x == 0\n    return 0\n  return f(x)\nprint f(1)")
        self.assertIn("recursion", r.stderr)

    def test_type_error(self):
        with self.assertRaises(TitusError):
            compile_source("x = 1\nx = true")

    def test_missing_value(self):
        with self.assertRaises(TitusError):
            compile_source("if false\n  x = 1\nprint x")


class Comparison(unittest.TestCase):
    def check(self, src):
        r, i = native(src)
        self.assertEqual((r.returncode, r.stderr), (0, ""))  # no leak, no bad access
        self.assertEqual(r.stdout, i.stdout)
        self.assertEqual(i.returncode, 0, i.stderr)


class MemoryTests(Comparison):
    def test_texts_and_lists(self):
        self.check(example("lists.titus"))

    def test_many_allocations(self):
        self.check(
            's = ""\nfor each i in range(0, 2000)\n  s = s + "é"\n  l = [s, "a"]\nprint len(s)'
        )

    def test_bad_index(self):
        r, _ = native("x = [1]\nprint x[5]")
        self.assertIn("out of range", r.stderr)

    def test_mixed_list(self):
        with self.assertRaises(TitusError):
            compile_source('x = [1, "a"]')


class RecordTests(Comparison):
    def test_records(self):
        self.check(example("users.titus"))

    def test_replace_fields_in_loop(self):
        self.check(
            'type P\n  name: text\n  tags: list of text\np = P("a", [])\nfor each i in range(0, 500)\n  p.name = p.name + "x"\n  append(p.tags, p.name)\n  p.tags = p.tags\nprint len(p.tags)'
        )

    def test_no_self_reference(self):
        with self.assertRaises(TitusError):
            compile_source("type N\n  next: N")

    def test_wrong_field_type(self):
        with self.assertRaises(TitusError):
            compile_source('type P\n  age: number\np = P("x")')

    def test_unknown_field(self):
        with self.assertRaises(TitusError):
            compile_source("type P\n  age: number\np = P(1)\nprint p.nam")


DB = 'allow database "t.db"\ndb = database("t.db")\ndb sql\n  CREATE TABLE u (n TEXT, a INTEGER)\ndb sql\n  INSERT INTO u VALUES (\'a\', 1)\n'


class SqlTests(Comparison):
    def test_shop(self):
        self.check(example("shop.titus"))

    def refuse(self, query, message):
        with self.assertRaisesRegex(TitusError, message):
            compile_source(DB + query)

    def test_unknown_column(self):
        self.refuse("db sql\n  SELECT nom FROM u", "no such column")

    def test_unknown_table(self):
        self.refuse("db sql\n  DELETE FROM users", "no such table")

    def test_quoted_value(self):
        self.refuse("x = \"a\"\ndb sql\n  SELECT n FROM u WHERE n = '{x}'", "quotes")

    def test_wrong_field_use(self):
        self.refuse('r = db sql\n  SELECT a FROM u\nprint r[0].a + "x"', "cannot use")

    def test_permission(self):
        with self.assertRaisesRegex(TitusError, "permission"):
            compile_source('db = database("t.db")')

    def test_null_value(self):
        r, _ = native(
            DB + "db sql\n  INSERT INTO u (n) VALUES ('b')\nr = db sql\n  SELECT a FROM u"
        )
        self.assertIn("missing", r.stderr)
