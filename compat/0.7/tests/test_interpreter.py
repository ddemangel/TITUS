import contextlib
import io
import tempfile
import unittest

from titus import TitusError, run


def out(src):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), tempfile.TemporaryDirectory() as d:
        run(src, d)
    return buf.getvalue().strip()


DB = 'allow database "t.db"\ndb = database("t.db")\ndb sql\n  CREATE TABLE u (n TEXT)\ndb sql\n  INSERT INTO u VALUES (\'a\')\n'


class Tests(unittest.TestCase):
    def test_exact_numbers(self):
        self.assertEqual(out("print 0.1 + 0.2 == 0.3"), "True")

    def test_functions_as_values(self):
        self.assertEqual(
            out("function d(x)\n  return x * 2\nfunction ap(f, v)\n  return f(v)\nprint ap(d, 4)"),
            "8",
        )

    def test_injection(self):
        self.assertEqual(
            out(
                DB + 'x = "\' OR 1=1 --"\nr = db sql\n  SELECT n FROM u WHERE n = {x}\nprint len(r)'
            ),
            "0",
        )

    def test_quoted_value_refused(self):
        with self.assertRaises(TitusError):
            out(DB + "x = \"a\"\nr = db sql\n  SELECT n FROM u WHERE n = '{x}'")

    def test_permission(self):
        with self.assertRaises(TitusError):
            out('db = database("t.db")')

    def test_secret_hidden(self):
        self.assertEqual(out('k = secret("abc")\nprint "{k}"'), "<secret>")

    def test_signature(self):
        src = 'k = signing_keys()\ns = sign("pay 10", k.private)\nprint verify("pay 10", s, k.public)\nprint verify("pay 1000", s, k.public)\nprint verify("pay 10", s, signing_keys().public)\nprint k.private'
        self.assertEqual(out(src).split(), ["True", "False", "False", "<secret>"])
