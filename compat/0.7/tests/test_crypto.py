"""Operational checks using fresh random keys, independent processes and engines."""

import os
import secrets
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from titus import TitusError, crypto
from titus.compiler import build, compile_source

ROOT = Path(__file__).resolve().parents[1]
SAVE = (ROOT / "examples/save.titus").read_text(encoding="utf-8")
LOAD = (ROOT / "examples/load.titus").read_text(encoding="utf-8")
LOAD_HEADER = "\n".join(LOAD.splitlines()[:4]) + "\n"
MESSAGE = "Paie 10 € à Zoé・東京 🐕"


class Crypto(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.env = {**os.environ, "TITUS_KEY_PASSWORD": secrets.token_hex(32)}
        self.path = self.root / "identity.pem"

    def execute(self, source, native=False, ok=True):
        f = self.root / "test.titus"
        f.write_text(source, encoding="utf-8")
        cmd = [build(f)] if native else [sys.executable, "-m", "titus", "run", str(f)]
        result = subprocess.run(
            cmd, cwd=ROOT, env=self.env, text=True, capture_output=True, timeout=20, check=False
        )
        self.assertNotIn("Traceback", result.stderr)
        self.assertNotIn("runtime error:", result.stderr)
        self.assertNotIn("AddressSanitizer", result.stderr)
        self.assertNotIn("LeakSanitizer", result.stderr)
        self.assertEqual(result.returncode, 0 if ok else 1, result.stderr)
        if ok:
            self.assertFalse(result.stderr)
        return result.stdout.strip() if ok else result.stderr

    def cross_check(self, writer):
        self.execute(SAVE, writer)
        produce = (
            LOAD_HEADER
            + f'''m = "{MESSAGE}"
print identity.public
print recipient.public
print sign(m,identity.private)
print encrypt(m,recipient.public)
'''
        )
        a, b, signature, box = self.execute(produce, writer).splitlines()
        self.assertEqual((len(a), len(b), len(signature)), (3904, 2368, 6618))
        check = (
            LOAD_HEADER
            + f'''print identity.public == "{a}"
print recipient.public == "{b}"
m = decrypt("{box}",recipient.private)
print m
print verify(m,"{signature}",identity.public)
print verify(m+"!","{signature}",identity.public)
print identity.private
'''
        )
        self.assertEqual(
            self.execute(check, not writer).splitlines(),
            ["True", "True", MESSAGE, "True", "False", "<secret>"],
        )

    def test_native_reads_python(self):
        self.cross_check(False)

    def test_python_reads_native(self):
        self.cross_check(True)

    def test_interpreter_examples(self):
        self.assertIn(
            "True\nModified order accepted:\nFalse",
            self.execute((ROOT / "examples/sign.titus").read_text()),
        )
        self.assertIn(
            "Bonjour, Titus 🌍", self.execute((ROOT / "examples/encrypt.titus").read_text())
        )

    def test_native_examples(self):
        for name in ["sign", "encrypt"]:
            src = (ROOT / f"examples/{name}.titus").read_text(encoding="utf-8")
            self.assertEqual(self.execute(src, True), self.execute(src))

    def test_bad_password(self):
        self.execute(SAVE)
        self.env["TITUS_KEY_PASSWORD"] = secrets.token_hex(32)
        for native in [True, False]:
            error = self.execute(LOAD, native, False)
            self.assertIn("cannot load encrypted key", error)
            self.assertNotIn(self.env["TITUS_KEY_PASSWORD"], error)

    def test_password_required(self):
        self.env.pop("TITUS_KEY_PASSWORD")
        for native in [True, False]:
            self.assertIn("TITUS_KEY_PASSWORD", self.execute(SAVE, native, False))
            self.assertFalse(self.path.exists())

    def test_files_are_encrypted_and_exclusive(self):
        self.execute(SAVE, True)
        before = self.path.read_bytes()
        self.assertTrue(before.startswith(b"-----BEGIN ENCRYPTED PRIVATE KEY-----"))
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
        for native in [False, True]:
            self.assertIn("already exists", self.execute(SAVE, native, False))
            self.assertEqual(self.path.read_bytes(), before)
            self.assertEqual(self.execute(LOAD, native), "True")

    def test_key_file_permissions(self):
        self.execute(SAVE)
        self.path.chmod(0o644)
        for native in [False, True]:
            self.assertIn("cannot load", self.execute(LOAD, native, False))

    def test_symlink_refused(self):
        self.execute(SAVE)
        original = self.path.rename(self.root / "saved.pem")
        self.path.symlink_to(original)
        for native in [False, True]:
            self.assertIn("cannot load", self.execute(LOAD, native, False))

    def test_permission_required(self):
        src = 'k=signing_keys()\nsave_key("identity.pem",k.private)'
        self.assertIn("permission denied", self.execute(src, False, False))
        with self.assertRaisesRegex(TitusError, "permission denied"):
            compile_source(src, self.root)

    def test_key_name_policy(self):
        for name in ("../a.pem", "/tmp/test.pem", "a.txt", ".pem", "folder/a.pem"):
            with self.assertRaises(TitusError):
                crypto.key_path(self.root, name)

    def test_wrong_key_family(self):
        src = 'k=encryption_keys()\nprint sign("x",k.private)'
        self.assertIn("matching private", self.execute(src, False, False))
        with self.assertRaises(TitusError):
            compile_source(src)
        self.execute(SAVE)
        for native in [False, True]:
            self.assertIn(
                "cannot load",
                self.execute(
                    'allow key "identity.pem"\nk=load_encryption_keys("identity.pem")',
                    native,
                    False,
                ),
            )

    def test_envelope_integrity(self):
        pair = crypto.encryption_keys()
        box = crypto.encrypt(MESSAGE, pair["public"])
        self.assertNotEqual(box, crypto.encrypt(MESSAGE, pair["public"]))
        self.assertEqual(MESSAGE, crypto.decrypt(box, pair["private"]))
        for index in (0, 7, 2183, 2207, len(box) - 1):
            modified = box[:index] + ("0" if box[index] != "0" else "1") + box[index + 1 :]
            with self.assertRaisesRegex(TitusError, "decryption failed"):
                crypto.decrypt(modified, pair["private"])

    def test_native_integrity(self):
        self.execute(SAVE)
        box = self.execute(LOAD_HEADER + 'print encrypt("example",recipient.public)')
        damaged = box[:-1] + ("e" if box[-1] != "e" else "a")
        self.assertIn(
            "decryption failed",
            self.execute(
                LOAD_HEADER + f'print decrypt("{damaged}",recipient.private)', True, False
            ),
        )

    def test_wrong_recipient(self):
        src = 'a=encryption_keys()\nb=encryption_keys()\nx=encrypt("a",a.public)\nprint decrypt(x,b.private)'
        for native in [False, True]:
            self.assertIn("decryption failed", self.execute(src, native, False))

    def test_wrong_signer_and_bad_inputs(self):
        src = 'a=signing_keys()\nb=signing_keys()\ns=sign("x",a.private)\nprint verify("x",s,b.public)\nprint verify("x","ab",a.public)\nprint verify("x",s,"bad")'
        for native in [False, True]:
            self.assertEqual(self.execute(src, native), "False\nFalse\nFalse")

    def test_empty_inputs(self):
        src = 'a=encryption_keys()\nx=encrypt("",a.public)\nprint len(decrypt(x,a.private))\nb=signing_keys()\nprint verify("",sign("",b.private),b.public)'
        for native in [False, True]:
            self.assertEqual(self.execute(src, native), "0\nTrue")

    def test_no_private_values_in_generated_c(self):
        with patch.dict(os.environ, self.env):
            code = compile_source(SAVE, self.root)
        self.assertNotIn(self.env["TITUS_KEY_PASSWORD"], code)
        self.assertNotIn("BEGIN PRIVATE KEY", code)
        self.assertNotIn("<openssl", compile_source("print 42"))

    def test_many_keys(self):
        src = '''for each i in range(0, 20)
  k = signing_keys()
  s = sign("canary",k.private)
  if not verify("canary",s,k.public)
    print "error"
  a = encryption_keys()
  b = encrypt("test",a.public)
  if decrypt(b,a.private) != "test"
    print "error"
print "ok"'''
        for native in [False, True]:
            self.assertEqual(self.execute(src, native), "ok")

    def test_signed_sql_order(self):
        src = (ROOT / "examples/orders.titus").read_text(encoding="utf-8")
        for native in [False, True]:
            self.assertEqual(
                self.execute(src, native),
                "Order 42 / 2 notebooks\nModified envelope accepted:\nFalse",
            )
