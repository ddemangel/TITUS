"""Run TITUS source as data with the release parser and interpreter in WebAssembly."""

import io
import json
from contextlib import redirect_stdout

from titus import TitusError, run
from titus.interpreter import Runtime, whole
from titus.syntax import NET_FUNCTIONS

_original = Runtime.__init__
_lookup = Runtime.lookup


def _range(start, end):
    a, b = whole(start), whole(end)
    if b - a > 200000:
        raise TitusError("range limit in browser: 200000")
    from decimal import Decimal

    return [Decimal(i) for i in range(a, b)]


def _init(self, base):
    _original(self, base)
    self.globals["range"] = _range


def _resolve(self, kind, name):
    if kind == "database" and name == ":memory:":
        return name
    raise TitusError(
        "browser: only SQLite :memory: is available, use the CLI for files and network"
    )


def _local(self, name, env):
    if name in NET_FUNCTIONS:
        raise TitusError("network requires the CLI")
    return _lookup(self, name, env)


Runtime.__init__ = _init
Runtime.resolve = _resolve
Runtime.lookup = _local


class Console(io.StringIO):
    def write(self, s):
        if self.tell() + len(s) > 65536:
            raise TitusError("browser output exceeds 64 KiB")
        return super().write(s)


def evaluate(source):
    console = Console()
    error = ""
    try:
        with redirect_stdout(console):
            run(source, "/home/pyodide")
    except (TitusError, RecursionError, ValueError, OSError) as exc:
        error = str(exc)
    return json.dumps({"out": console.getvalue(), "error": error})
