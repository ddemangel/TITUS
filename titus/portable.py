"""Small runtime for generated Python projects. No interpreter or source loader."""

import hashlib
import sqlite3
from pathlib import Path
from types import SimpleNamespace

from . import sql as _sql


class Access:
    def __init__(self, source):
        self.base = Path(source).resolve().parent
        self.allowed = set()
        self.db = None

    def allow(self, kind, name):
        if (kind, name) != ("database", ":memory:") and not (
            kind == "read" and name not in ("", ".", "..") and Path(name).name == name
        ):
            raise ValueError("unsupported portable resource")
        self.allowed.add((kind, name))

    def database(self, name):
        if ("database", name) not in self.allowed or name != ":memory:":
            raise PermissionError("missing database permission")
        if self.db is None:
            self.db = sqlite3.connect(name, isolation_level=None, cached_statements=0)
            self.db.execute("PRAGMA trusted_schema=OFF")
            self.db.set_authorizer(_sql.authorize)
        return self.db

    def file_sha256(self, name):
        if ("read", name) not in self.allowed:
            raise PermissionError("missing read permission")
        path = self.base / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 48 * 1024 * 1024:
            raise ValueError("expected a regular file of at most 48 MiB")
        with path.open("rb") as f:
            raw = f.read(48 * 1024 * 1024 + 1)
        if len(raw) > 48 * 1024 * 1024:
            raise ValueError("file too large")
        return hashlib.sha256(raw).hexdigest()

    def close(self):
        if self.db is not None:
            self.db.close()
            self.db = None


def sql(db, query, params):
    cur = db.execute(query, params)
    try:
        cols = [col[0] for col in cur.description or ()]
        if len(set(cols)) != len(cols):
            raise ValueError("duplicate columns")
        return [dict(zip(cols, row, strict=True)) for row in cur]
    finally:
        cur.close()


def ensure(condition, message):
    if type(condition) is not bool or not isinstance(message, str):
        raise ValueError("ensure expects a boolean and a message")
    if not condition:
        raise ValueError(message)
    return True


def field(row, name):
    v = row[name]
    if type(v) not in (str, int):
        raise ValueError("expected a text or integer column")
    return str(v)


def statement(query, args):
    return (0, query, args)


def once(db, scope, name, writes, capture):
    return _sql.apply_once(db, scope, name, writes, capture=capture)


def signing_keys():
    from .crypto import signing_keys as new

    return SimpleNamespace(**new())


def encryption_keys():
    from .crypto import encryption_keys as new

    return SimpleNamespace(**new())


def sign(message, key):
    from .crypto import sign as run

    return run(message, key)


def verify(message, proof, key):
    from .crypto import verify as run

    return run(message, proof, key)


def encrypt(message, key):
    from .crypto import encrypt as run

    return run(message, key)


def decrypt(message, key):
    from .crypto import decrypt as run

    return run(message, key)
