"""Cross-engine tests for the TITUS core, memory optimizations and bounded I/O."""

import os
import subprocess
import sys
import tempfile
import threading
import unittest
import zlib
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from titus import TitusError, crypto, data, frontend, syntax
from titus.bytecode import build_bytecode
from titus.compiler import build, compile_source, native_libraries
from titus.direct import build_direct
from titus.network import Network, address

ROOT = Path(__file__).resolve().parents[1]


class Core(unittest.TestCase):
    def test_equivalent_trees(self):
        ops = [op for group in syntax.LEVELS for op in group]
        examples = [
            '"a""b"',
            "[]",
            "not -a.b[c[1]]",
            "a + b * c - d",
            "obj.if.field",
            "not not true or false",
            "f(1, g([]),)[2](b).x",
            "[1, 2,][0]",
            "(((x)))",
            "f()()",
            "0.001",
        ]
        examples.extend(f"-x {a} f(1) {b} arr[2]" for a in ops for b in ops)
        for text in examples:
            with self.subTest(text=text):
                parts = syntax.tokens(text, 1)
                self.assertEqual(frontend.parse(parts), syntax.parse(parts))

    def test_errors(self):
        for text in (
            "",
            "x.",
            "f(",
            "[1 2]",
            "if",
            "a.3",
            "x[1",
            "f(,)",
            "1+a b",
            "true or",
            "()",
            "x[]",
            "[1,,2]",
        ):
            for fn in (frontend.parse, syntax.parse):
                with self.subTest(text=text, fn=fn), self.assertRaises(TitusError):
                    fn(syntax.tokens(text, 1))

    def test_emitter_is_live(self):
        with patch.dict(os.environ, TITUS_NATIVE_CORE=""):
            unit = frontend.compiler_unit("emit.titus")
            with patch.dict(unit, generate=lambda words, counts: ["/* backend marker */"]):
                self.assertIn("/* backend marker */", compile_source("print 7"))
        with patch.dict(os.environ, TITUS_NATIVE_CORE="relative"):
            with self.assertRaisesRegex(TitusError, "absolute"):
                compile_source("print 13")

    def test_native_parser_source(self):
        unit = (ROOT / "titus/core/parse.titus").read_text()
        self.assertIn(
            "parse_tokens", compile_source(unit + '\nresult = parse_tokens(["num"], ["2"])\n')
        )

    def test_provider_selection(self):
        for features in [{"keys", "crypto"}, {"once"}, {"sql"}]:
            with self.assertRaises(TitusError):
                native_libraries(features, "rustcrypto")
        with patch.dict(os.environ, TITUS_RUSTCRYPTO_LIB="not_absolute"):
            with self.assertRaisesRegex(TitusError, "absolute"):
                native_libraries({"crypto"}, "rustcrypto")
        self.assertEqual(native_libraries({"pack"}, "openssl"), ["-lz"])


class Programs(unittest.TestCase):
    def invoke(self, source, mode, **opts):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "app.titus"
            src.write_text(source, encoding="utf-8")
            if mode == "run":
                cmd = [sys.executable, "-m", "titus", src]
            elif mode == "pyz":
                cmd = [sys.executable, build_bytecode(src)]
            else:
                cmd = [mode(src, **opts)]
            return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=30)

    def check(self, source, want, modes=("run", "pyz", build, build_direct), **opts):
        for mode in modes:
            with self.subTest(mode=mode):
                r = self.invoke(source, mode, **opts)
                self.assertEqual((r.returncode, r.stderr, r.stdout), (0, "", want))

    def test_cross_engine_packet(self):
        text = "Menton, 東京. " * 500
        packet = data.pack_text(text)
        self.assertTrue(packet.startswith("tp1z:"))
        src = f'''s = "{text}"
p = pack_text(s)
print unpack_text(p) == s
print unpack_text("{packet}") == s
print pack_text("")
print pack_text("42 | 2 carnets")
'''
        self.check(src, "True\nTrue\ntp1r:\ntp1r:42 | 2 carnets\n", compact=True)
        for mode in (build, build_direct):
            r = self.invoke(f'print pack_text("{text}")', mode)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(data.unpack_text(r.stdout.strip()), text)

    def test_sql_packet(self):
        self.check(
            """allow database ":memory:"
db=database(":memory:")
db sql
  CREATE TABLE journal (entry TEXT)
value="l'été de 日本"
for each i in range(0, 9)
  value=value+value
packet=pack_text(value)
db sql
  INSERT INTO journal VALUES ({packet})
rows=db sql
  SELECT entry FROM journal
print unpack_text(rows[0].entry) == value
""",
            "True\n",
        )

    def test_malformed_packets(self):
        packet = data.pack_text("a" * 4096)
        invalid_hex = (packet[:14] + "z" + packet[15:], packet[:-1] + "z")
        invalid_utf8 = "tp1z:00001000:" + zlib.compress(b"\xff" * 4096).hex()
        for value in (
            "",
            "tp1z:",
            packet + "00",
            packet[:-2],
            packet.upper(),
            *invalid_hex,
            packet.replace("00001000", "00001001"),
            packet.replace("00001000", "01000001"),
            invalid_utf8,
        ):
            with self.assertRaises(TitusError):
                data.unpack_text(value)
        for value in (packet + "00", invalid_utf8, *invalid_hex):
            for mode in (build, build_direct):
                r = self.invoke(f'print unpack_text("{value}")', mode)
                self.assertEqual(r.returncode, 1, r.stderr)
                self.assertIn("invalid text packet", r.stderr)

    def test_bounds_and_types(self):
        noisy = "".join(chr(32 + (i * 29) % 90) for i in range(128))
        self.assertEqual(data.pack_text(noisy), "tp1r:" + noisy)
        for value in ("é" * (data.PACK_MAX // 2 + 1), 42, None, ["token"]):
            with self.assertRaises(TitusError):
                data.pack_text(value)
        with self.assertRaises(TitusError):
            compile_source('print pack_text(secret("token"))')

    def test_user_defined_names(self):
        self.check(
            """function pack_text(x)
  return x+1
function cancel(x)
  return x+1
print cancel(pack_text(40))
""",
            "42\n",
        )

    def test_range_lazy(self):
        self.check(
            """function first()
  for each n in range(1, 1000001)
    return n
  return 0
function alt(a,b)
  return [b,a]
function shadow(range)
  for each i in range(1,5)
    print i
print first()
shadow(alt)
values=range(3,5)
append(values,7)
print values
""",
            "1\n5\n1\n[3, 4, 7]\n",
            ("run", "pyz"),
        )

    def test_native_large_list(self):
        self.check(
            """items=[]
for each n in range(0,10000)
  append(items,n)
print len(text(items))
print text(["東京", "été"])
""",
            "58890\n[東京, été]\n",
            (build, build_direct),
        )

    def test_stream_demo(self):
        result = subprocess.check_output(
            [sys.executable, "-m", "titus", "demo", "stream"], cwd=ROOT, text=True, timeout=30
        )
        counts = [int(line.split(" = ")[1]) for line in result.splitlines()]
        self.assertEqual(counts[:3], [25, 1, 24])
        self.assertGreater(counts[3], counts[4])
        self.assertGreater(counts[4], 0)

    def test_network_programs(self):
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                content = self.path[1:].encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)

        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            thread = threading.Thread(target=server.serve_forever)
            thread.start()
            try:
                url = f"http://127.0.0.1:{server.server_port}"
                self.check(
                    f'''allow network "{url}"
x = "{url}"
jobs = [get_json_async(x+"/42")]
index = wait_any(jobs)
print wait(jobs[index])
for each row in get_json_stream([x+"/3", x+"/8", x+"/5"], 2)
  print row
''',
                    "42\n3\n8\n5\n",
                    ("run", "pyz"),
                )
            finally:
                server.shutdown()
                thread.join()

    @unittest.skipUnless(os.environ.get("TITUS_RUSTCRYPTO_LIB"), "optional RustCrypto library")
    def test_provider_interop(self):
        author = crypto.signing_keys()
        recipient = crypto.encryption_keys()
        msg = "Menton 東京"
        proof = crypto.sign(msg, author["private"])
        program = f'''msg="{msg}"
author=signing_keys()
proof=sign(msg,author.private)
print author.public
print proof
print verify(msg,proof,author.public)
print verify(msg+"X",proof,author.public)
print verify(msg,"{proof}","{author["public"]}")
print encrypt(msg,"{recipient["public"]}")
r=encryption_keys()
print decrypt(encrypt("",r.public),r.private)==""
'''
        for mode in (build, build_direct):
            result = self.invoke(program, mode, provider="rustcrypto", compact=True)
            self.assertEqual((result.returncode, result.stderr), (0, ""))
            pk, sig, good, bad, other, packet, empty = result.stdout.splitlines()
            self.assertEqual([good, bad, other, empty], ["True", "False", "True", "True"])
            self.assertTrue(crypto.verify(msg, sig, pk))
            self.assertFalse(crypto.verify(msg + "x", sig, pk))
            self.assertEqual(crypto.decrypt(packet, recipient["private"]), msg)
            with self.assertRaises(TitusError):
                crypto.decrypt(packet[:-2], recipient["private"])


class Async(unittest.TestCase):
    url = "http://127.0.0.1:8082"

    def setUp(self):
        runtime = SimpleNamespace(allowed={"network": {address(self.url)[0]}})
        self.net = Network(runtime)
        self.addCleanup(self.net.close)

    def test_stream_preflight(self):
        with patch("titus.network.request") as request:
            with self.assertRaisesRegex(TitusError, "denied"):
                self.net.get_json_stream([self.url, "https://example.org"])
            for width in (Decimal(0), Decimal(5), Decimal("1.1"), True, "2"):
                with self.assertRaises(TitusError):
                    self.net.get_json_stream([self.url], width)
            request.assert_not_called()

    def test_order_snapshot_and_early_stop(self):
        inputs = [self.url + f"/{n}" for n in range(37)]
        with patch("titus.network.request", side_effect=lambda origin, path: path) as req:
            stream = self.net.get_json_stream(inputs)
            inputs.clear()
            self.assertEqual(list(stream), [f"/{i}" for i in range(37)])
            self.assertEqual(req.call_count, 37)
            stream = self.net.get_json_stream([self.url] * 30, Decimal(3))
            self.assertEqual(next(stream), "/")
            self.assertEqual(len(self.net.streaming), 2)
            stream.close()
            self.assertFalse(self.net.streaming)
            self.assertLessEqual(req.call_count, 40)

    def test_stream_failure(self):
        with patch("titus.network.request", side_effect=TitusError("failed")):
            with self.assertRaisesRegex(TitusError, "failed"):
                list(self.net.get_json_stream([self.url] * 50))
            self.assertFalse(self.net.streaming)

    def test_wait_and_cancel(self):
        gate = threading.Barrier(5, timeout=10)
        allow = threading.Event()

        def fetch(origin, path):
            gate.wait()
            if path != "/2":
                allow.wait(10)
            return path

        with patch("titus.network.request", side_effect=fetch):
            try:
                jobs = [self.net.get_json_async(self.url + f"/{i}") for i in range(4)]
                pending = self.net.get_json_async(self.url)
                self.assertTrue(self.net.cancel(pending))
                with self.assertRaises(TitusError):
                    self.net.wait(pending)
                gate.wait()
                self.assertEqual(self.net.wait_any(jobs), Decimal(2))
                self.assertFalse(self.net.cancel(jobs[0]))
                self.assertEqual(self.net.wait(jobs[2]), "/2")
                with self.assertRaises(TitusError):
                    self.net.wait_any(jobs)
            finally:
                allow.set()
            for i in (0, 1, 3):
                self.assertEqual(self.net.wait(jobs[i]), f"/{i}")
            self.assertFalse(self.net.jobs)

    def test_combined_limit(self):
        with patch("titus.network.request", return_value=42):
            tasks = [self.net.get_json_async(self.url) for _ in range(13)]
            with self.assertRaisesRegex(TitusError, "slots"):
                self.net.get_json_stream([self.url] * 4)
            self.assertEqual(list(self.net.get_json_stream([self.url] * 19, Decimal(3))), [42] * 19)
            for task in tasks:
                self.assertEqual(self.net.wait(task), 42)
