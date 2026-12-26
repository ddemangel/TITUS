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
    if action in (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH):
        return sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_FUNCTION and (second or "").lower() == "load_extension":
        return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK
