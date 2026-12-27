"""One SQL parameter grammar for SQLite and C. Values never enter the SQL string."""

import sqlite3
from dataclasses import dataclass

from .syntax import TitusError, path_tree


@dataclass(frozen=True)
class Query:
    text: str
    schema_text: str
    params: tuple
    verb: str


def prepare(source):
    fragments = []
    params = []
    words = []
    pos = 0
    while pos < len(source):
        ch = source[pos]
        if source[pos : pos + 2] in ("--", "/*"):
            endmark = "\n" if ch == "-" else "*/"
            end = source.find(endmark, pos + 2)
            if end < 0 and ch == "/":
                raise TitusError("unterminated SQL comment")
            pos = len(source) if end < 0 else end + len(endmark)
            fragments.append(" ")
        elif ch in ("'", '"', chr(96), "["):
            close = "]" if ch == "[" else ch
            start = pos
            pos += 1
            while pos < len(source):
                if source[pos] in "{}":
                    raise TitusError("remove quotes around {values}")
                if source[pos] == close:
                    pos += 1
                    if close == "]" or source[pos : pos + 1] != close:
                        break
                pos += 1
            else:
                raise TitusError("unterminated SQL quotes")
            fragments.append(source[start:pos])
        elif ch == "{":
            end = source.find("}", pos + 1)
            if end < 0:
                raise TitusError("unclosed SQL value")
            params.append(path_tree(source[pos + 1 : end]))
            fragments.append(None)
            pos = end + 1
        elif ch in "}?$:@":
            raise TitusError("use {name} for every SQL parameter")
        elif ch == ";":
            if source[pos + 1 :].strip():
                raise TitusError("one SQL statement per block")
            break
        elif ch.isalpha() or ch == "_":
            start = pos
            pos += 1
            while pos < len(source) and (source[pos].isalnum() or source[pos] == "_"):
                pos += 1
            words.append(source[start:pos].lower())
            fragments.append(source[start:pos])
        else:
            fragments.append(ch)
            pos += 1
    verb = words[0] if words else ""
    if verb not in ("select", "insert", "update", "delete", "create", "drop") or (
        verb in ("create", "drop") and words[1:2] != ["table"]
    ):
        raise TitusError(f"SQL '{verb}' is not supported")
    if verb == "create" and ("as" in words or params):
        raise TitusError("use CREATE TABLE with explicit columns and no parameters")
    if "returning" in words:
        raise TitusError("RETURNING is not supported")
    return Query(
        "".join("?" if x is None else x for x in fragments),
        "".join("NULL" if x is None else x for x in fragments),
        tuple(params),
        verb,
    )


def authorize(action, first, second, *_):
    if (first or "").lower() == "__titus_once_v1":
        return sqlite3.SQLITE_DENY
    return _common_policy(action, first, second)


def _common_policy(action, first, second, *_):
    if action in (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH):
        return sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_FUNCTION and (second or "").lower() == "load_extension":
        return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK


def _fingerprint(plan):
    """Frame each exact prepared SQL string and its typed bindings, as in native/once.c."""
    from hashlib import sha256

    digest = sha256()

    def feed(tag, value):
        raw = str(value).encode("utf-8")
        digest.update(tag + str(len(raw)).encode("ascii") + b":")
        digest.update(raw)

    for line, query, args in plan:
        feed(b"Q", query)
        for arg in args:
            if type(arg) not in (int, str):
                raise TitusError(f"line {line}: once accepts only integers and text")
            feed(b"I" if type(arg) is int else b"T", arg)
    return digest.hexdigest()


def apply_once(con, scope, request, plan, *, capture=False):
    """Commit a receipt and all direct SQL effects together, or roll back the whole group."""
    if any(
        type(x) is not str or not 1 <= len(x.encode("utf-8")) <= 256 or "\0" in x
        for x in (scope, request)
    ):
        raise TitusError("once IDs must be 1..256 UTF-8 bytes without NUL")
    signature = _fingerprint(plan)
    con.execute("BEGIN IMMEDIATE")
    try:
        # Only these constant metadata statements may access the internal table.
        con.set_authorizer(_common_policy)
        try:
            con.execute(
                "CREATE TABLE IF NOT EXISTS main.__titus_once_v1 ("
                "scope TEXT NOT NULL, request TEXT NOT NULL, fingerprint TEXT NOT NULL,"
                "PRIMARY KEY(scope,request)) WITHOUT ROWID"
            )
            previous = con.execute(
                "SELECT fingerprint FROM main.__titus_once_v1 WHERE scope=? AND request=?",
                (scope, request),
            ).fetchone()
            if previous is None:
                con.execute(
                    "INSERT INTO main.__titus_once_v1(scope,request,fingerprint) VALUES(?,?,?)",
                    (scope, request, signature),
                )
            elif previous[0] != signature:
                raise TitusError("once conflict: same ID, different SQL or values")
        finally:
            con.set_authorizer(authorize)
        if previous is None:
            for line, query, args in plan:
                try:
                    cur = con.execute(query, args)
                    try:
                        if capture and cur.rowcount == 0:
                            con.rollback()
                            return "rejected"
                        if cur.rowcount != 1:
                            raise TitusError(f"line {line}: once expected one affected row")
                    finally:
                        cur.close()
                except sqlite3.Error as exc:
                    raise TitusError(f"line {line}: {exc}") from None
        con.commit()
        return "applied" if previous is None else "replay"
    except BaseException:
        con.rollback()
        raise
