"""Small runtime interface for applications compiled to CPython bytecode."""

import sqlite3
import sys
from contextlib import contextmanager
from pathlib import Path

from .interpreter import OPS, Record, Runtime, db_value, execute_query, whole
from .sql import apply_once
from .syntax import TitusError
from .values import Secret

ERRORS = (
    TitusError,
    sqlite3.Error,
    OSError,
    ArithmeticError,
    TypeError,
    ValueError,
    IndexError,
    RecursionError,
)


class Host(Runtime):
    @contextmanager
    def at(self, n):
        try:
            yield
        except ERRORS as error:
            if isinstance(error, TitusError) and str(error).startswith("line "):
                raise
            raise TitusError(f"line {n}: {error}") from None

    def permit(self, kind, value):
        self.allowed[kind].add(self.resolve(kind, value))

    def register(self, env, name, params, body):
        if name in env:
            raise TitusError("duplicate or reserved name")

        def fn(*args):
            if len(args) != len(params):
                raise TitusError(f"{name} expects {len(params)} value(s)")
            return body({**env, **dict(zip(params, args, strict=True))})

        env[name] = fn

    def update(self, record, field, value):
        if not isinstance(record, Record) or field not in record:
            raise TitusError(f"no field '{field}'")
        self.check(value, self.types[record.kind][field])
        record[field] = value

    @staticmethod
    def field(record, key):
        if not isinstance(record, dict) or key not in record:
            raise TitusError(f"no field '{key}'")
        return record[key]

    @staticmethod
    def index(value, index):
        if isinstance(value, dict) and isinstance(index, str):
            if index not in value:
                raise TitusError("missing field")
            return value[index]
        index = whole(index)
        if not isinstance(value, (list, str)) or index < 0 or index >= len(value):
            raise TitusError("index out of range")
        return value[index]

    @staticmethod
    def operator(op, left, right):
        if isinstance(left, Secret) or isinstance(right, Secret):
            raise TitusError("a secret cannot be used here")
        return OPS[op](left, right)

    @staticmethod
    def callable(fn):
        if not callable(fn):
            raise TitusError("this is not a function")
        return fn

    @staticmethod
    def select(con, statement, params):
        return execute_query(con, statement, [db_value(v) for v in params])

    @staticmethod
    def commit_once(con, scope, request, writes, capture):
        if not isinstance(con, sqlite3.Connection):
            raise TitusError("once expects a database")
        plan = [(n, text, [db_value(a) for a in values]) for n, text, values in writes]
        return apply_once(con, scope, request, plan, capture=capture)


def start(main):
    rt = Host(Path(sys.argv[0]).resolve().parent)
    try:
        main(rt, rt.globals)
    except (TitusError, ImportError, RecursionError) as error:
        print(f"TITUS • {error}", file=sys.stderr)
        raise SystemExit(1) from None
    finally:
        rt.close()
