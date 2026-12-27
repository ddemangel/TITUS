"""TITUS 0.3 acceptance tests. No services or pre-existing keys are used."""

import http.client
import json
import os
import secrets
import ssl
import subprocess
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from titus import TitusError, packages, run
from titus.compiler import build, compile_source
from titus.data import csv_parse, csv_text, json_parse, json_text
from titus.demos import APPS, create
from titus.network import LIMIT

ROOT = Path(__file__).resolve().parents[1]


class Project(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.env = {
            **os.environ,
            "PYTHONPATH": str(ROOT),
            "TITUS_KEY_PASSWORD": secrets.token_hex(32),
        }

    def evaluate(self, source):
        out = StringIO()
        with redirect_stdout(out):
            run(source, self.root)
        return out.getvalue().strip()

    def cli(self, *args, ok=True):
        child = subprocess.run(
            [sys.executable, "-m", "titus", *args],
            cwd=self.root,
            env=self.env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertNotIn("Traceback", child.stderr)
        self.assertNotIn(self.env["TITUS_KEY_PASSWORD"], child.stdout + child.stderr)
        self.assertEqual(child.returncode, 0 if ok else 1, child.stderr)
        return (child.stdout if ok else child.stderr).strip()

    def native(self, source, ok=True):
        f = self.root / "main.titus"
        f.write_text(source, encoding="utf-8")
        child = subprocess.run(
            [build(f)], cwd=self.root, capture_output=True, text=True, timeout=10
        )
        self.assertEqual(child.returncode, 0 if ok else 1, child.stderr)
        return (child.stdout if ok else child.stderr).strip()


class Formats(Project):
    def test_decimals_no_roundtrip_loss(self):
        text = '{"n":123456789012345678901234.567890123456789,"data":[null,true,"東京"]}'
        self.assertEqual(json_text(json_parse(text)), text)

    def test_json_duplicate_nonfinite_syntax(self):
        for example in ['{"a":1,"a":2}', "NaN", "[Infinity]", "{", '{"x":0,}']:
            with self.subTest(example=example), self.assertRaises(TitusError):
                json_parse(example)

    def test_csv_quotes_newline_unicode(self):
        text = 'name,qty\r\n"東京, ""青""\n2",3\r\n'
        self.assertEqual(csv_text(csv_parse(text)), text)

    def test_csv_rejects_bad_shapes(self):
        for data in ["", "a,a\n1,2", "a,b\n1", 'a\n"oops', "a,\n4,5"]:
            with self.subTest(data=data), self.assertRaises(TitusError):
                csv_parse(data)
        with self.assertRaises(TitusError):
            csv_text([{"x": "1"}, {"y": "2"}])

    def test_structured_files(self):
        result = self.evaluate("""allow read "a.json"
allow read "a.csv"
allow write "a.json"
allow write "a.csv"
type Item
  title: text
  count: number
write_json("a.json", [Item("a, 東京", 2.50)])
items = read_json("a.json")
write_csv("a.csv",items)
print read_csv("a.csv")[0].title
print items[0]["count"]""")
        self.assertEqual(result, "a, 東京\n2.50")
        self.assertEqual((self.root / "a.csv").stat().st_mode & 0o077, 0)

    def test_name_access(self):
        self.assertEqual(self.evaluate('print json_parse("{{""a-b"":5}}")["a-b"]'), "5")
        with self.assertRaisesRegex(TitusError, "missing field"):
            self.evaluate('print json_parse("{{}}")["a-b"]')

    def test_secret_values_not_serializable(self):
        for expr in (
            'json_text([secret("abc")])',
            "csv_text([signing_keys()])",
            "json_text(encryption_keys())",
            'sha256(secret("abc"))',
        ):
            with self.subTest(expr=expr), self.assertRaises(TitusError):
                self.evaluate("print " + expr)

    def test_output_is_exclusive(self):
        src = 'allow write "hello"\nwrite_text("hello","東京")'
        self.evaluate(src)
        with self.assertRaisesRegex(TitusError, "already exists"):
            self.evaluate(src.replace("東京", "Paris"))
        self.assertEqual((self.root / "hello").read_text(encoding="utf-8"), "東京")

    def test_write_needs_explicit_path(self):
        for allow in ("", 'allow write "."', 'allow write "else"', 'allow read "x"'):
            with self.assertRaises(TitusError):
                self.evaluate(allow + '\nwrite_text("x","ok")')
        self.assertFalse((self.root / "x").exists())

    def test_symlink_refused(self):
        (self.root / "alias").symlink_to(self.root / "else")
        with self.assertRaisesRegex(TitusError, "symlink"):
            self.evaluate('allow write "alias"\nwrite_text("alias","abc")')
        self.assertFalse((self.root / "else").exists())

    def test_error_hint_and_no_literal_disclosure(self):
        f = self.root / "a.titus"
        f.write_text("print siging_keys()\n")
        message = self.cli(f, ok=False)
        self.assertIn("did you mean 'signing_keys'", message)
        self.assertIn("1 │", message)
        f.write_text('print 1 + secret("DO_NOT_PRINT")')
        self.assertNotIn("DO_NOT_PRINT", self.cli(f, ok=False))

    def test_numeric_csv_conversion(self):
        self.assertEqual(
            self.evaluate((ROOT / "playground/studio/data.titus").read_text()).splitlines()[-1],
            "Total = 5",
        )

    def test_lazy_builtin_load(self):
        code = 'import sys,titus;titus.run("print 5");print("titus.crypto" in sys.modules)'
        result = subprocess.run(
            [sys.executable, "-c", code], cwd=ROOT, text=True, capture_output=True, check=True
        )
        self.assertEqual(result.stdout.strip(), "5\nFalse")

    def test_new_names_do_not_break_old_variables(self):
        code = "wait = 42\njson_text = 1\nprint wait + json_text"
        self.assertEqual(self.evaluate(code), self.native(code))
        code = "function ensure(a)\n  return a + 1\nprint ensure(1)"
        self.assertEqual(self.evaluate(code), self.native(code))


class Projects(Project):
    def test_module_both_engines_and_changed_file(self):
        lib = self.root / "prices.titus"
        lib.write_text("function discount(x)\n  return x-5")
        digest = packages.add(self.root, lib)
        self.assertEqual(packages.check(self.root), {"prices": digest})
        src = "use prices\nprint discount(42)"
        self.assertEqual(self.evaluate(src), "37")
        self.assertEqual(self.native(src), "37")
        (self.root / "modules/prices.titus").write_text("function discount(x)\n  return x")
        with self.assertRaisesRegex(TitusError, "changed"):
            self.evaluate(src)
        with self.assertRaisesRegex(TitusError, "changed"):
            compile_source(src, self.root)

    def test_pkg_cli(self):
        (self.root / "score.titus").write_text("function score(x)\n  return x+1")
        self.cli("pkg", "add", "score.titus")
        self.assertEqual(self.cli("pkg", "list"), self.cli("pkg", "check"))
        self.assertIn("already installed", self.cli("pkg", "add", "score.titus", ok=False))
        with self.assertRaisesRegex(TitusError, "duplicate module"):
            self.evaluate("use score\nuse score")

    def test_module_no_top_level_actions(self):
        for code in ["print 2", 'allow read "x"', "use missing", ""]:
            f = self.root / "bad.titus"
            f.write_text(code)
            with self.assertRaises(TitusError):
                packages.add(self.root, f)
        self.assertFalse((self.root / "titus.lock").exists())

    def test_missing_and_nested_import(self):
        for code in ("use ghost", "if true\n  use ghost"):
            with self.assertRaisesRegex(TitusError, "line "):
                self.evaluate(code)

    def test_cli_copy_and_duplicate(self):
        self.cli("new", "orders", "shop")
        self.assertEqual(self.cli("shop/main.titus"), self.cli("demo"))
        self.assertIn("new project", self.cli("new", "orders", "shop", ok=False))
        self.assertIn("encrypt(", self.cli("demo", "--source"))

    def test_apps(self):
        result = self.cli("demo", "all")
        for out in [
            "REFUS | 42 | 20 carnets\n1\n42 | 2 carnets",
            "octet par octet",
            "signature valide",
            "O'Neil × 4",
            "東京 × 1",
            '[{"id":42,"name":"Carnet"}]',
            "3 mesures vérifiées",
        ]:
            self.assertIn(out, result)
        self.assertEqual(result.count("Modification détectée"), 2)
        self.assertFalse(list(self.root.iterdir()))

    def test_vault_binary_and_wrong_password(self):
        project = self.root / "vault"
        create("vault", project)
        raw = os.urandom(18021)
        (project / "sample.bin").write_bytes(raw)
        self.cli("vault/seal.titus")
        previous = self.env["TITUS_KEY_PASSWORD"]
        self.env["TITUS_KEY_PASSWORD"] = secrets.token_hex(32)
        self.cli("vault/open.titus", ok=False)
        self.assertFalse((project / "recovered.bin").exists())
        self.env["TITUS_KEY_PASSWORD"] = previous
        self.cli("vault/open.titus")
        self.assertEqual((project / "recovered.bin").read_bytes(), raw)

    def test_api_creation_and_bad_inputs(self):
        src = (
            (APPS / "api/server.titus")
            .read_text()
            .replace(":8765", ":0")
            .replace("handle, 0)", "handle, 4)")
        )
        (self.root / "server.titus").write_text(src)
        with subprocess.Popen(
            [sys.executable, "-m", "titus", "server.titus"],
            cwd=self.root,
            env=self.env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        ) as p:
            try:
                port = int(p.stdout.readline().strip().rsplit(":", 1)[1])
                for path, data, mime, status in [
                    ("/missing", None, None, 404),
                    ("/orders", "bad", "application/json", 400),
                    ("/orders", "{}", "text/plain", 415),
                    ("/orders", None, None, 200),
                ]:
                    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                    try:
                        conn.request(
                            "GET" if data is None else "POST",
                            path,
                            data,
                            {"Content-Type": mime} if mime else {},
                        )
                        with conn.getresponse() as res:
                            self.assertEqual(res.status, status)
                            if status == 200:
                                self.assertEqual(res.read(), b"[]")
                    finally:
                        conn.close()
                _, err = p.communicate(timeout=10)
                self.assertEqual(p.returncode, 0, err)
            finally:
                if p.poll() is None:
                    p.kill()
                    p.wait()

    def test_database_parameter_roundtrip(self):
        root = self.root / "store"
        create("database", root)
        (root / "items.csv").write_text("id,name,quantity\n7,O'Neil,8\n")
        for _ in range(2):
            self.cli("store/import.titus")
        self.assertEqual(self.cli("store/list.titus"), "7 | O'Neil × 8")

    def test_audit_changed_manifest(self):
        root = self.root / "reports"
        create("audit", root)
        self.cli("reports/audit.titus")
        with (root / "report.json").open("a") as out:
            out.write(" ")
        self.assertIn("manifest signature rejected", self.cli("reports/verify.titus", ok=False))

    def test_ensure_both_engines(self):
        self.assertEqual(self.native('print ensure(true,"ok")'), "True")
        with self.assertRaisesRegex(TitusError, "halt"):
            self.evaluate('ensure(false,"halt")')
        self.assertIn("halt", self.native('ensure(false,"halt")', ok=False))

    def test_range_total_native(self):
        for expr, expected in [("1,100001", "5000050000"), ("11,2", "0"), ("-3,2", "-5")]:
            code = f"print sum(range({expr}))"
            self.assertEqual(self.native(code), expected)
            self.assertEqual(self.evaluate(code), expected)
        overflow = "print sum(range(9223372036854775805,9223372036854775807))"
        self.assertIn("too large", self.native(overflow, ok=False))

    def test_interpreter_only_errors(self):
        for src in ('allow network "example.com"', 'allow write "file"', 'print read_csv("file")'):
            with self.assertRaisesRegex(TitusError, "interpreter"):
                compile_source(src, self.root)


class Transport(Project):
    def start_server(self, tls=False):
        gate = threading.Barrier(2, timeout=4)
        self.seen = []
        events = self.seen

        class Endpoint(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                events.append(self.path)
                if self.path.startswith("/parallel/"):
                    gate.wait()
                payload = json.dumps({"path": self.path}).encode()
                if self.path == "/big":
                    payload = b" " * (LIMIT + 5)
                if self.path == "/move":
                    self.send_response(303)
                    self.send_header("Location", "/moved")
                else:
                    self.send_response(200)
                self.send_header(
                    "Content-Type", "text/plain" if self.path == "/txt" else "application/json"
                )
                self.end_headers()
                self.wfile.write(payload)

        server = ThreadingHTTPServer(("127.0.0.1", 0), Endpoint)
        self.addCleanup(server.server_close)
        if tls:
            key = self.root / "tls.key"
            cert = self.root / "tls.crt"
            subprocess.run(
                [
                    "openssl",
                    "req",
                    "-x509",
                    "-newkey",
                    "ec",
                    "-pkeyopt",
                    "ec_paramgen_curve:prime256v1",
                    "-nodes",
                    "-days",
                    "1",
                    "-subj",
                    "/CN=localhost",
                    "-addext",
                    "subjectAltName=IP:127.0.0.1",
                    "-keyout",
                    key,
                    "-out",
                    cert,
                ],
                capture_output=True,
                check=True,
            )
            ctx = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
            ctx.minimum_version = ssl.TLSVersion.TLSv1_2
            ctx.load_cert_chain(cert, key)
            server.socket = ctx.wrap_socket(server.socket, server_side=True)
        t = threading.Thread(target=server.serve_forever, args=(0.03,), daemon=True)
        t.start()
        self.addCleanup(t.join, 3)
        self.addCleanup(server.shutdown)
        origin = ("https" if tls else "http") + f"://127.0.0.1:{server.server_port}"
        self.pre = f'allow network "{origin}"\nbase="{origin}"\n'

    def test_two_async_requests_overlap(self):
        self.start_server()
        source = (
            self.pre
            + """a=get_json_async(base+"/parallel/1")
b=get_json_async(base+"/parallel/2")
print wait(b).path
print wait(a).path"""
        )
        self.assertEqual(self.evaluate(source), "/parallel/2\n/parallel/1")

    def test_client_local_tls(self):
        self.start_server(True)
        with patch.dict(os.environ, {"SSL_CERT_FILE": str(self.root / "tls.crt")}):
            self.assertEqual(
                self.evaluate(self.pre + 'print get_json(base+"/q?x=3").path'), "/q?x=3"
            )

    def test_tls_untrusted(self):
        self.start_server(True)
        with self.assertRaisesRegex(TitusError, "SSL"):
            self.evaluate(self.pre + "print get_json(base)")

    def test_http_errors_limits_and_redirect(self):
        self.start_server()
        for route, error in [("/move", "303"), ("/txt", "JSON response"), ("/big", "exceeds")]:
            with self.subTest(route=route), self.assertRaisesRegex(TitusError, error):
                self.evaluate(self.pre + f'print get_json(base+"{route}")')
        self.assertNotIn("/moved", self.seen)

    def test_must_match_origin_before_transport(self):
        with patch("titus.network.request") as request:
            for origin in (
                "https://example.com:8443",
                "https://example.org",
                "https://sub.example.com",
            ):
                with self.assertRaisesRegex(TitusError, "permission denied"):
                    self.evaluate(f'allow network "example.com"\nprint get_json("{origin}/x")')
            request.assert_not_called()

    def test_listener_is_local(self):
        for target in [
            "http://localhost:3000",
            "http://0.0.0.0:8000",
            "https://example.com",
            "http://127.0.0.1",
        ]:
            with self.assertRaises(TitusError):
                self.evaluate(f'allow listen "{target}"')

    def test_client_declaration_format(self):
        for origin in [
            "http://example.com",
            "https://example.com/path",
            "https://a@b",
            "https://a#b",
            "https://x:0",
        ]:
            with self.assertRaises(TitusError):
                self.evaluate(f'allow network "{origin}"')

    def test_pending_budget(self):
        with (
            patch("titus.network.request", return_value=1),
            self.assertRaisesRegex(TitusError, "16"),
        ):
            self.evaluate(
                'allow network "example.com"\nfor each i in range(0,17)\n  x=get_json_async("https://example.com")'
            )

    def test_completed_handle_consumed(self):
        self.start_server()
        with self.assertRaisesRegex(TitusError, "pending request"):
            self.evaluate(self.pre + "x=get_json_async(base)\nwait(x)\nwait(x)")
