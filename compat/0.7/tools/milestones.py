"""Run the 0.1–1.0 evidence checks from a checkout. Never changes release state."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from contract import verify

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
CLI = [PY, "-m", "titus"]


def run(*args, cwd=ROOT, env=None):
    cmd = subprocess.run(
        args, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, timeout=600, check=True
    )
    return cmd.stdout.strip()


def check_targets(tmp):
    cross = {}
    for name in ("math", "lists", "users"):
        path = ROOT / "examples" / (name + ".titus")
        expected = run(*CLI, path)
        wasm = tmp / (name + ".wasm")
        pe = tmp / (name + ".exe")
        run(*CLI, "build", path, "--target", "wasm32-wasi", "-o", wasm)
        if run("node", ROOT / "tools/run_wasi.mjs", wasm) != expected:
            raise SystemExit(f"WASI disagrees on {name}")
        run(*CLI, "build", path, "--target", "windows-x86_64", "-o", pe)
        buf = pe.read_bytes()
        offset = int.from_bytes(buf[60:64], "little")
        if (
            buf[offset : offset + 6] != b"PE\0\0\x64\x86"
            or buf[offset + 24 : offset + 26] != b"\x0b\x02"
        ):
            raise SystemExit("expected PE32+ for x86-64")
        cross[name] = {
            "wasi": "output matched",
            "windows": "PE32+ x86-64 generated",
            "wasm_sha256": hashlib.sha256(wasm.read_bytes()).hexdigest(),
        }
        if os.name == "nt":
            if run(pe) != expected:
                raise SystemExit(f"Windows disagrees on {name}")
            cross[name]["windows"] = "output matched"
    return cross


def check_bundle(folder, tmp, version):
    extension = ".exe" if os.name == "nt" else ""
    cli = folder / ("titus" + extension)
    compiler = folder / ("titusc" + extension)
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON") and k != "VIRTUAL_ENV"}
    if run(compiler, "--version", env={**env, "PATH": ""}, cwd=tmp) != version:
        raise SystemExit("compiler differs from checkout")
    if "Energy = 1.35 kWh" not in run(cli, "demo", "meter", env={**env, "PATH": ""}, cwd=tmp):
        raise SystemExit("bundled meter demo failed")
    math = ROOT / "examples/math.titus"
    app = tmp / ("native" + extension)
    run(compiler, math, "--backend", "direct", "-o", app, cwd=tmp, env=env)
    if run(app, cwd=tmp, env={**env, "PATH": ""}) != run(*CLI, math):
        raise SystemExit("standalone native app differs")
    return "embedded Python and direct native build verified on this host"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cross", action="store_true", help="also require zig cc and Node.js 22+")
    parser.add_argument("--bundle", type=Path, help="trusted local directory with titus and titusc")
    parser.add_argument(
        "--require-evidence",
        action="store_true",
        help="fail if review documents are missing",
    )
    args = parser.parse_args()
    version = run(*CLI, "--version")
    stages = {}
    stages["0.1"] = run(PY, "tools/canary.py", "--native", "--direct", "--bytecode").splitlines()
    stages["0.2"] = run(*CLI, "demo", "orders").splitlines()
    stages["0.3"] = [run(*CLI, "demo", case).splitlines() for case in ("compiler", "schema")]
    run(PY, "-m", "unittest", "tests.test_roadmap", "tests.test_05")
    stages["0.4"] = run(*CLI, "demo", "meter").splitlines()
    stages["0.5"] = "checked sum, lazy iteration, list formatting and text packets tested"
    stages["0.6"] = json.loads(run(PY, "tools/once_canary.py", "--direct", "--bytecode"))
    stages["0.6"]["stream"] = run(*CLI, "demo", "stream").splitlines()
    with tempfile.TemporaryDirectory() as work:
        tmp = Path(work)
        stages["0.7"] = check_targets(tmp) if args.cross else "not run (add --cross)"
        stages["0.8"] = (
            check_bundle(args.bundle.resolve(), tmp, version)
            if args.bundle
            else "not run (add --bundle DIR)"
        )
    stages["0.9"] = {
        "scope": "seed subset, native expression parser and C11 emitter with host type checking",
        "compiler_core": run(PY, "tools/build_core.py").splitlines(),
        "observations": run(PY, "tools/bootstrap.py").splitlines(),
    }
    stages["1.0"] = verify(CLI, version.split()[-1])
    print(json.dumps({"version": version, "stages": stages}, indent=2, ensure_ascii=False))
    return 2 if args.require_evidence and not stages["1.0"]["evidence_complete"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
