"""Differential checks for trusted, deterministic programs in the portable profile."""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .syntax import TitusError

ENGINES = ("bytecode", "c11", "direct", "python", "rust", "roundtrip")
LIMIT = 1024 * 1024


def _fixtures(parent, permissions):
    files = {}
    remaining = 48 * LIMIT
    for kind, name in sorted(permissions):
        if kind != "read":
            continue
        path = parent / name  # Writer has already checked that name is one component.
        if (
            path.suffix.lower() not in {".txt", ".json", ".csv", ".bin"}
            or path.is_symlink()
            or not path.is_file()
            or path.stat().st_size > remaining
        ):
            raise TitusError(
                "verify needs adjacent regular .txt/.json/.csv/.bin data (48 MiB total)"
            )
        with path.open("rb") as stream:
            data = stream.read(remaining + 1)
        remaining -= len(data)
        if remaining < 0:
            raise TitusError("verify input too large")
        files[name] = data
    return files


def _rust(project):
    cargo = shutil.which("cargo")
    if not cargo:
        raise TitusError("Rust requires Cargo. Install it or select --engines bytecode python")
    args = [cargo, "build", "--release", "--message-format=json"]
    if (project / "Cargo.lock").exists():
        args.append("--locked")
    build = subprocess.run(
        args,
        cwd=project,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=420,
        encoding="utf-8",
    )
    if build.returncode:
        raise TitusError("Rust build failed. Check Cargo, dependencies and the converted project")
    for line in build.stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if (
            event.get("reason") == "compiler-artifact"
            and event.get("executable")
            and event["target"]["kind"] == ["bin"]
            and event["target"]["name"].startswith("program-")
        ):
            return [event["executable"]]
    raise TitusError("Cargo did not produce the requested executable")


def _execute(engine, args, folder):
    # Keep outputs private, including on an assertion failure or differing signature.
    with tempfile.TemporaryFile() as output:
        try:
            result = subprocess.run(
                args,
                cwd=folder,
                stdin=subprocess.DEVNULL,
                stdout=output,
                stderr=subprocess.DEVNULL,
                timeout=30,
            )
        except subprocess.TimeoutExpired:
            raise TitusError(f"{engine} timed out") from None
        if result.returncode:
            raise TitusError(
                f"{engine} failed (exit {result.returncode}). Run it separately for diagnostics"
            )
        output.seek(0)
        data = output.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise TitusError(f"{engine} output exceeds 1 MiB")
    return data.decode("utf-8").replace("\r\n", "\n")


def _compare(actual, expected, engine, reference):
    if actual != expected:
        common = 0
        for a, b in zip(actual, expected, strict=False):
            if a != b:
                break
            common += 1
        line = 1 + actual.count("\n", 0, common)
        raise TitusError(f"{engine} differs from {reference} at output line {line}")


def verify(path, engines=ENGINES, expect=None):
    """Run a snapshot on each selected engine. Fail on missing tools or disagreement."""
    from .convert import Writer, convert

    if getattr(sys, "frozen", False):
        raise TitusError("verify needs the Python installation of TITUS")
    if not engines or len(set(engines)) != len(engines) or not set(engines) <= set(ENGINES):
        raise TitusError("select one or more distinct verification engines")
    if path.suffix != ".titus":
        raise TitusError("verify expects a trusted .titus file")
    path = path.resolve()
    text = path.read_text(encoding="utf-8")
    profile = Writer(False)
    profile.render(text)
    files = _fixtures(path.parent, profile.permissions)
    expected = expect.read_text(encoding="utf-8") if expect is not None else None
    python = [sys.executable, "-X", "utf8"]
    launcher = [
        *python,
        "-I",
        "-c",
        "import sys; sys.path.insert(0,sys.argv.pop(1)); from titus.cli import main; sys.exit(main())",
        str(Path(__file__).resolve().parents[1]),
    ]
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        source = root / "program.titus"
        source.write_text(text, encoding="utf-8")
        py = Path(convert(source, "python", project=root / "python"))
        if "rust" in engines or "roundtrip" in engines:
            rs = Path(convert(py, "rust", project=root / "rust"))
        if "roundtrip" in engines:
            convert(rs, "titus", output=root / "back.titus")

        for engine in ("titus", *engines):
            folder = root / engine
            folder.mkdir(exist_ok=True)
            for name, data in files.items():
                with (folder / name).open("xb") as f:
                    f.write(data)
            src = folder / "program.titus"
            if engine == "python":
                command = [*python, "-E", "-s", str(py)]
            elif engine == "rust":
                command = _rust(folder)
            else:
                shutil.copyfile(root / "back.titus" if engine == "roundtrip" else source, src)
                if engine in ("titus", "roundtrip"):
                    command = [*launcher, str(src)]
                elif engine == "bytecode":
                    from .bytecode import build_bytecode

                    command = [*python, "-I", build_bytecode(src)]
                elif engine == "c11":
                    from .compiler import build

                    command = [build(src)]
                else:
                    from .direct import build_direct

                    command = [build_direct(src)]
            actual = _execute(engine, command, folder)
            if engine == "titus":
                if expected is not None:
                    _compare(actual, expected.replace("\r\n", "\n"), engine, "--expect")
                expected = actual
            else:
                _compare(actual, expected, engine, "titus")
            print("PASS", engine, flush=True)
    label = " and expected file" if expect is not None else ""
    print(f"PASS {len(engines) + 1} executions{label} agree")
