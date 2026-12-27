"""Experimental single-source targets built with an optional Zig C toolchain."""

import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from .c11 import render
from .compiler import flags, lower
from .syntax import TitusError

CROSS_TARGETS = {
    "wasm32-wasi": (".wasm", "wasm32-wasi"),
    "windows-x86_64": (".exe", "x86_64-windows-gnu"),
}


def cross_build(source, output, target):
    src = Path(source).absolute()
    if src.suffix != ".titus" or target not in CROSS_TARGETS:
        raise TitusError("expected a .titus source and a supported cross target")
    ext, triple = CROSS_TARGETS[target]
    dest = Path(output).absolute() if output else src.with_suffix(ext)
    if dest.exists() or dest.is_symlink():
        raise TitusError("output exists, choose another name")
    program = lower(src.read_text(encoding="utf-8"), src.parent)
    if program.features - {"range"}:
        raise TitusError(
            "this cross target currently excludes SQLite, once, compression and cryptography"
        )
    command = flags("TITUS_ZIG", "zig")
    if not command:
        raise TitusError("TITUS_ZIG must name the Zig driver")
    with TemporaryDirectory(dir=dest.parent) as tmp:
        folder = Path(tmp)
        unit = folder / "program.c"
        binary = folder / ("program" + ext)
        unit.write_text(render(program), encoding="utf-8")
        try:
            proc = subprocess.run(
                [
                    *command,
                    "cc",
                    "-target",
                    triple,
                    "-std=c11",
                    "-O2",
                    "-g0",
                    str(unit),
                    "-o",
                    str(binary),
                ],
                capture_output=True,
                text=True,
                timeout=420,
            )
        except FileNotFoundError:
            raise TitusError("install the optional Zig driver or set TITUS_ZIG") from None
        if proc.returncode:
            raise TitusError(f"{target} build failed. {proc.stderr[-1200:]}")
        with binary.open("rb") as stream:
            if not stream.read(8).startswith(b"MZ" if ext == ".exe" else b"\0asm\1\0\0\0"):
                raise TitusError("unexpected compiler output")
        os.link(binary, dest)
    return str(dest)
