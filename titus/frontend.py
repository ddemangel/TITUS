"""Host the TITUS precedence parser and unpack its postfix records for type checking."""

import hashlib
import os
import struct
import subprocess
import tempfile
from contextlib import contextmanager, suppress
from contextvars import ContextVar
from functools import lru_cache
from pathlib import Path

from .syntax import WORDS, TitusError

# A compilation owns one parser process. No job state crosses compilation,
# thread or task boundaries. Normal builds use the installed TITUS bytecode.
_active = ContextVar("titus_parser", default=None)
CORE_DIR = Path(__file__).parent / "core"


def fingerprint():
    digest = hashlib.sha256(b"TITUS/core/v2\0")
    for name in ("parse.titus", "emit.titus"):
        digest.update((CORE_DIR / name).read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def encode_words(words):
    raw = bytearray()
    for word in words:
        encoded = word.encode("utf-8")
        raw.extend(struct.pack(">I", len(encoded)))
        raw.extend(encoded)
    return raw


def _parse_remote(proc, errors, kinds, values):
    def read(n):
        raw = proc.stdout.read(n)
        if len(raw) != n:
            raise EOFError
        return raw

    def count():
        return struct.unpack(">I", read(4))[0]

    try:
        proc.stdin.write(
            b"P" + struct.pack(">I", len(kinds)) + encode_words(kinds) + encode_words(values)
        )
        proc.stdin.flush()
        return [read(count()).decode("utf-8") for _ in range(count())]
    except (BrokenPipeError, EOFError):
        proc.wait(timeout=10)
        errors.seek(0)
        error = errors.read(2048).decode("utf-8", "replace").strip()
        if error.startswith("TITUS error at line "):
            error = error.partition(": ")[2]
        raise TitusError(error or "native compiler parser failed") from None


@contextmanager
def parser_session():
    path = os.environ.get("TITUS_NATIVE_CORE")
    if not path:
        yield
        return
    if not Path(path).is_absolute():
        raise TitusError("TITUS_NATIVE_CORE must point to a trusted absolute executable")
    with (
        tempfile.TemporaryFile() as errors,
        subprocess.Popen(
            [path, "--parse"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors
        ) as proc,
    ):
        token = _active.set((proc, errors))
        try:
            proc.stdin.write(fingerprint().encode("ascii"))
            yield
        finally:
            _active.reset(token)
            with suppress(BrokenPipeError):
                proc.stdin.close()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                raise TitusError("native compiler parser did not exit") from None
        if proc.returncode:
            raise TitusError("native compiler parser failed")


@lru_cache(maxsize=2)
def compiler_unit(name):
    """Compile installed compiler code only. User input is passed as inert vectors."""
    from .bytecode import Generator
    from .hosted import Host
    from .syntax import blocks

    root = Path(__file__).parent / "core"
    path = root / name
    gen = Generator()
    gen.block(blocks(path.read_text(encoding="utf-8")))
    namespace = {}
    exec(compile("\n".join(gen.lines), str(path), "exec"), namespace)
    # These pure compiler units have only function and type definitions at the
    # top level. Every invocation creates its own cursor, lists and call frames.
    vm = Host(root)
    namespace["main"](vm, vm.globals)
    return vm.globals


def parse(parts):
    kinds = ["reserved" if k == "name" and value in WORDS else k for k, value in parts]
    try:
        values = [t[1] for t in parts]
        if remote := _active.get():
            tape = _parse_remote(*remote, kinds, values)
        else:
            tape = compiler_unit("parse.titus")["parse_tokens"](kinds, values)
    except TitusError as exc:
        # Source locations in diagnostics are supplied by the enclosing statement.
        message = str(exc)
        if message.startswith("line "):
            message = message.partition(": ")[2]
        raise TitusError(message) from None
    stack = []
    for i in range(0, len(tape), 2):
        op, arg = tape[i : i + 2]
        if op == "atom":
            kind, value = parts[int(arg)]
            if kind == "str":
                tree = ("str", value[1:-1])
            elif kind == "num":
                tree = ("num", value)
            elif value in ("true", "false"):
                tree = ("bool", value == "true")
            else:
                tree = ("var", value)
        elif op == "un":
            tree = ("un", arg, stack.pop())
        elif op == "op":
            right = stack.pop()
            tree = ("op", arg, stack.pop(), right)
        elif op == "field":
            tree = ("field", stack.pop(), arg)
        elif op == "index":
            index = stack.pop()
            tree = ("index", stack.pop(), index)
        elif op in ("list", "invoke"):
            start = len(stack) - int(arg)
            args = stack[start:]
            del stack[start:]
            if op == "list":
                tree = ("list", args)
            else:
                fn = stack.pop()
                tree = ("call", fn[1], args) if fn[0] == "var" else ("apply", fn, args)
        else:
            raise TitusError("invalid compiler operation")
        stack.append(tree)
    if len(stack) != 1:
        raise TitusError("malformed compiler expression")
    return stack[0]
