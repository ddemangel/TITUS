"""Rebuild the tiny seed compiler twice and compile an independent test program."""

import hashlib
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "bootstrap"


def verify():
    with tempfile.TemporaryDirectory() as work:
        folder = Path(work)
        for name in ("seed.titus", "runtime.hpp", "sample.titus"):
            shutil.copyfile(SEED / name, folder / name)

        def execute(*args):
            return subprocess.run(
                args, cwd=folder, check=True, stdout=subprocess.PIPE, timeout=90
            ).stdout

        def build(name, contents):
            path = folder / name
            unit = path.with_suffix(".cpp")
            unit.write_bytes(contents)
            execute(
                *shlex.split(os.environ.get("CXX", "c++")),
                "-std=c++17",
                "-Werror=return-type",
                unit,
                "-o",
                path,
            )
            return path

        def interpret(name):
            return subprocess.run(
                [sys.executable, "-m", "titus", folder / name],
                cwd=ROOT,
                check=True,
                stdout=subprocess.PIPE,
                timeout=90,
            ).stdout

        shutil.copyfile(folder / "seed.titus", folder / "input.titus")
        stage1 = interpret("seed.titus")
        stage2 = execute(build("compiler1", stage1))
        compiler2 = build("compiler2", stage2)
        stage3 = execute(compiler2)
        if not stage1 == stage2 == stage3:
            raise SystemExit("stage sources differ")
        print("PASS • C++ output of three stages matches", hashlib.sha256(stage3).hexdigest())
        shutil.copyfile(folder / "sample.titus", folder / "input.titus")
        actual = execute(build("sample", execute(compiler2)))
        if actual != interpret("sample.titus") or actual != b'5050\n610\nTITUS "OK"\n':
            raise SystemExit("sample differs")
        print("PASS • arithmetic, recursion, loops and strings", actual.decode().splitlines())


if __name__ == "__main__":
    verify()
