"""Reparse and regenerate both TITUS compiler passes twice. Keep the final native core on request."""

import argparse
import hashlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def build(output=None):
    from titus import c11
    from titus.compiler import NATIVE, flags, lower
    from titus.frontend import CORE_DIR, fingerprint

    if output and (output.exists() or output.is_symlink()):
        raise SystemExit("use a new compiler core path")
    src = "\n".join(
        (CORE_DIR / name).read_text(encoding="utf-8") for name in ("parse.titus", "emit.titus")
    )
    # Force specialisation of the two entry points. This probe main is never run.
    src += '\nresult=generate([""],[0])\ntape=parse_tokens(["num"],["1"])\n'

    def unit():
        program = lower(src)
        if program.features:
            raise SystemExit("unexpected generator dependencies")

        def symbol(name):
            (item,) = [sym for sym, _ in program.functions if sym.endswith("_" + name)]
            return item

        return "\n".join(
            [
                "#define main unused_probe",
                f'#define CORE_ID "{fingerprint()}"',
                f"#define CORE_GENERATE {symbol('generate')}",
                f"#define CORE_PARSE {symbol('parse_tokens')}",
                *c11.prelude(program, "openssl"),
                *c11.emit(c11.encode(program)),
                (NATIVE / "core_driver.c").read_text(encoding="utf-8"),
            ]
        )

    def compile_case(case):
        program = lower(case.read_text(encoding="utf-8"), case.parent)
        return c11.render(program)

    with (
        tempfile.TemporaryDirectory(dir=output.parent if output else None) as w,
        patch.dict(os.environ, TITUS_NATIVE_CORE=""),
    ):
        tmp = Path(w)
        cases = [p for p in sorted((ROOT / "examples").glob("*.titus")) if p.name != "demo.titus"]
        cases.append(ROOT / "titus/apps/budget/main.titus")
        expected = {case: compile_case(case) for case in cases}
        source = unit()
        for stage in range(1, 3):
            cfile = tmp / f"generator{stage}.c"
            native = tmp / f"generator{stage}"
            cfile.write_text(source, encoding="utf-8")
            subprocess.run(
                [*flags("CC", "cc"), "-std=c11", "-O2", cfile, "-o", native],
                check=True,
                timeout=180,
            )
            os.environ["TITUS_NATIVE_CORE"] = str(native)
            reproduced = unit()
            if reproduced != source:
                raise SystemExit(f"generation {stage} differs")
            source = reproduced
            print("PASS generation", stage, hashlib.sha256(source.encode()).hexdigest(), flush=True)
        for case in cases:
            if compile_case(case) != expected[case]:
                raise SystemExit(f"compiler output differs on {case.name}")
        print(f"PASS {len(cases)} additional programs including SQL, keys, receipts and encryption")
        if output:
            os.link(native, output)
            print(output)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("-o", type=Path)
    opt = cli.parse_args()
    build(opt.o.absolute() if opt.o else None)
