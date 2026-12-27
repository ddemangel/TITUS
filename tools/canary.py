"""Small end-to-end canary. All databases and keys stay inside temporary folders."""

import argparse
import os
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = {
    "math": ["Sum 1..10 = 55", "6765", "ok"],
    "lists": ["Hello Zoé", "[0, 1, 4, 9, 16]"],
    "users": ["Alice from Lyon", "Paris", "[admin]"],
    "shop": ["Alice is 34", "Rows leaked by the attack:\n0"],
    "sign": [
        "Original order accepted:\nTrue",
        "Modified order accepted:\nFalse",
        "Private key: <secret>",
    ],
    "encrypt": ["Bonjour, Titus 🌍", "Private key: <secret>"],
    "orders": ["Order 42 / 2 notebooks", "Modified envelope accepted:\nFalse"],
    "save": ["Saved encrypted keys"],
    "load": ["True"],
    "demo": ["rows leaked: []", "API key: <secret>", "Blocked: line"],
}


def check(mode, reference=None):
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "TITUS_KEY_PASSWORD": secrets.token_hex(32)}

        def call(*args):
            result = subprocess.run(
                args, cwd=ROOT, env=env, timeout=45, check=False, text=True, capture_output=True
            )
            if result.returncode or result.stderr:
                raise SystemExit(f"{mode}: {result.stderr[:1000]}")
            return result.stdout.strip()

        for name, expected in CASES.items():
            if mode in ("native", "direct") and name == "demo":
                continue
            f = Path(tmp) / f"{name}.titus"
            f.write_bytes((ROOT / "examples" / f.name).read_bytes())
            cmd = [sys.executable, "-m", "titus"]
            if mode == "direct":
                call(*cmd, "build", f, "--backend", "direct")
                output = call(f.with_suffix(".direct"))
            elif mode == "bytecode":
                call(*cmd, "build", f, "--backend", "bytecode")
                output = call(sys.executable, "-I", f.with_suffix(".pyz"))
            elif mode == "native":
                call(*cmd, "build", f)
                output = call(f.with_suffix(""))
            else:
                output = call(*cmd, "run", f)
            if (
                any(value not in output for value in expected)
                or env["TITUS_KEY_PASSWORD"] in output
            ):
                raise SystemExit(f"unexpected output: {mode}/{f.name}")
            if reference is not None and output != reference[name]:
                raise SystemExit(f"{mode}/{f.name} differs from interpreter output")
            results[name] = output
            print(f"PASS {mode:11s} {f.name}")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--native", action="store_true", help="also compile and run the native subset"
    )
    parser.add_argument(
        "--direct", action="store_true", help="also compile and run direct assembly"
    )
    parser.add_argument("--bytecode", action="store_true", help="also run isolated CPython apps")
    options = parser.parse_args()
    expected = check("interpreter")
    if options.native:
        check("native", expected)
    if options.direct:
        check("direct", expected)
    if options.bytecode:
        check("bytecode", expected)
