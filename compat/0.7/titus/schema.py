"""Optional SQLite shape check on a trusted, standalone offline snapshot."""

import json
import sqlite3
from contextlib import closing

from . import sql
from .packages import expand
from .syntax import TitusError


def _walk(nodes):
    for node in nodes:
        yield node
        yield from _walk(node["body"])


def _shape(con, table):
    # Only metadata. Never select user rows or interpolate an identifier into SQL.
    info = con.execute(
        'SELECT type, wr, strict FROM pragma_table_list WHERE "schema" = ? '
        "AND name = ? COLLATE NOCASE",
        ("main", table),
    ).fetchone()
    if not info or info[0] != "table":
        return None
    cols = con.execute(
        'SELECT name, type, "notnull", dflt_value, pk, hidden '
        "FROM pragma_table_xinfo(?, ?) ORDER BY cid",
        (table, "main"),
    ).fetchall()
    return info[1:], cols


def _expected(nodes):
    paths = set()
    tables = {}
    for node in _walk(nodes):
        parts = node["t"]
        for i in range(len(parts) - 2):
            if parts[i : i + 2] == [("name", "database"), ("op", "(")]:
                # The native checker accepts redundant parentheses around literals.
                j = i + 2
                while j < len(parts) and parts[j] == ("op", "("):
                    j += 1
                if j == len(parts) or parts[j][0] != "str":
                    raise TitusError("--against requires exactly one literal database target")
                paths.add(parts[j][1])
        if not node["sql"]:
            continue
        query = sql.prepare("\n".join(node["sql"]))
        if query.verb != "create":
            continue
        # A fresh connection per declaration exposes repeated, incompatible
        # IF NOT EXISTS declarations instead of silently retaining the first.
        with closing(sqlite3.connect(":memory:")) as declared:
            declared.execute("PRAGMA trusted_schema=OFF")
            declared.set_authorizer(sql.authorize)
            declared.execute(query.text)
            row = declared.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT GLOB 'sqlite_*'"
            ).fetchone()
            if not row:
                raise TitusError(f"line {node['n']}: expected a main table")
            name = row[0]
            key = name.translate(_ASCII_LOWER)
            shape = _shape(declared, name)
            if not shape or not shape[1]:
                raise TitusError(f"line {node['n']}: unsupported table declaration")
            if key in tables and shape != tables[key][2]:
                raise TitusError(
                    f"line {node['n']}: conflicting declarations for {json.dumps(name)}"
                )
            tables.setdefault(key, (node["n"], name, shape))
    if len(paths) != 1:
        raise TitusError("--against requires exactly one literal database target")
    if not tables:
        raise TitusError("--against needs CREATE TABLE declarations in the program")
    return tables.values()


_ASCII_LOWER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")


def _difference(expected, actual):
    if actual is None:
        return "missing ordinary table"
    flags, columns = expected
    other_flags, other = actual
    if flags != other_flags:
        return "STRICT or WITHOUT ROWID differs"
    if len(columns) != len(other):
        return f"expected {len(columns)} columns, found {len(other)}"
    labels = (
        "name",
        "type",
        "NOT NULL",
        "default",
        "primary key position",
        "generated or hidden flag",
    )
    for pos, (a, b) in enumerate(zip(columns, other, strict=True), 1):
        for i, (x, y) in enumerate(zip(a, b, strict=True)):
            if x != y:
                if i == 0:
                    return f"column {pos}: expected {json.dumps(x)}, found {json.dumps(y)}"
                return f"column {pos} {json.dumps(a[0])}: {labels[i]} differs"
    return None


def _snapshot(path):
    if not path.is_file() or path.stat().st_size == 0:
        raise TitusError("--against needs a non-empty, standalone SQLite snapshot")
    if any(path.with_name(path.name + suffix).exists() for suffix in ("-wal", "-shm", "-journal")):
        raise TitusError("SQLite sidecar present: supply a separate closed backup")
    stat = path.stat()
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns


def check_against(source, base, path):
    """Run after the regular native check. Do not execute TITUS or open its target."""
    if sqlite3.sqlite_version_info < (3, 37, 0):
        raise TitusError("--against requires SQLite 3.37 or newer")
    path = path.resolve()
    identity = _snapshot(path)
    try:
        tables = _expected(expand(source, base))
        # Immutable mode is only appropriate for a closed, stable copy.
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as snapshot:
            snapshot.execute("PRAGMA trusted_schema=OFF")
            snapshot.execute("PRAGMA query_only=ON")
            for line, table, expected in tables:
                error = _difference(expected, _shape(snapshot, table))
                if error:
                    raise TitusError(
                        f"line {line}: schema mismatch in {json.dumps(table)}: {error}"
                    )
    except sqlite3.Error:
        raise TitusError(
            "cannot inspect SQLite metadata, check the snapshot and declarations"
        ) from None
    if identity != _snapshot(path):
        raise TitusError("snapshot changed during check")
    return len(tables)
