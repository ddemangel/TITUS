"""Translate and run all five examples from clean projects, including Cargo release builds."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples/quickstart"


def execute(*command, folder=ROOT):
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env["PYTHONUTF8"] = "1"
    env.setdefault("CARGO_TARGET_DIR", str(ROOT / "build" / "portable"))
    return subprocess.run(
        command,
        cwd=folder,
        env=env,
        encoding="utf-8",
        check=True,
        stdout=subprocess.PIPE,
        timeout=420,
    ).stdout


def interop(base):
    # Cross library boundaries using only public keys, signatures and ciphertext.
    sys.path.insert(0, str(ROOT))
    from titus import crypto
    from titus.convert import convert

    author = crypto.signing_keys()
    recipient = crypto.encryption_keys()
    msg = "Menton, 東京. 2 carnets"
    proof = crypto.sign(msg, author["private"])
    src = base / "interop.titus"
    code = f'''message = "{msg}"
print verify(message, "{proof}", "{author["public"]}")
buyer = signing_keys()
print buyer.public
print sign(message,buyer.private)
print encrypt(message,"{recipient["public"]}")
'''
    src.write_text(code, encoding="utf-8")
    rs = base / "bridge"
    convert(src, "rust", project=rs)
    lines = execute("cargo", "run", "--release", "--locked", "--quiet", folder=rs).splitlines()
    ok, public, signature, packet = lines
    if (
        ok != "True"
        or not crypto.verify(msg, signature, public)
        or crypto.verify(msg + "!", signature, public)
    ):
        raise SystemExit("signature interoperability failure")
    if crypto.decrypt(packet, recipient["private"]) != msg:
        raise SystemExit("envelope interoperability failure")
    print("PASS Rust and PyCA signatures in both directions, Rust envelope read by PyCA")


def main():
    cli = [sys.executable, "-m", "titus"]
    sources = sorted(EXAMPLES.glob("*.titus"))
    if len(sources) != 5:
        raise SystemExit("expected all five portable examples")
    with tempfile.TemporaryDirectory() as work:
        for i, original in enumerate(sources):
            base = Path(work) / str(i)
            base.mkdir()
            py = base / "py"
            rs = base / "rs"
            execute(*cli, "convert", original, "--to", "python", "--project", py)
            execute(*cli, "convert", py / "main.py", "--to", "rust", "--project", rs)
            files = {"titus": original, "python": py / "main.py", "rust": rs / "src/main.rs"}
            for other in (py, rs, base):
                if original.name.startswith("05_"):
                    shutil.copyfile(EXAMPLES / "events.txt", other / "events.txt")
            want = execute(*cli, original)
            for lang, path in files.items():
                if path.read_text(encoding="utf-8") != original.with_suffix(path.suffix).read_text(
                    encoding="utf-8"
                ):
                    raise SystemExit(f"stale example {original.stem} / {lang}")
                for target, reference in files.items():
                    if target == lang:
                        continue
                    out = base / (lang + "-to-" + target + reference.suffix)
                    execute(*cli, "convert", path, "--to", target, "-o", out)
                    if target == "titus":
                        got = execute(*cli, out)
                        if got != want:
                            raise SystemExit(f"round trip failed {out.name}: {got!r}")
                    elif out.read_text(encoding="utf-8") != reference.read_text(encoding="utf-8"):
                        raise SystemExit(f"source mismatch {out.name}")
            for name, result in [
                ("Python", execute(sys.executable, "main.py", folder=py)),
                ("Rust", execute("cargo", "run", "--release", "--locked", "--quiet", folder=rs)),
            ]:
                if result != want:
                    raise SystemExit(f"{name} mismatch for {original.stem}: {result!r} vs {want!r}")
            print(
                f"PASS {original.stem} · 6 directions · TITUS / Python / Rust · {want.splitlines()}",
                flush=True,
            )

        interop(Path(work))


if __name__ == "__main__":
    main()
