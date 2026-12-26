"""Reference runtime. A run owns its connections and its expression cache."""

import operator
import sqlite3
from decimal import Decimal
from pathlib import Path

from . import crypto, sql
from .crypto import Secret
from .syntax import TitusError, blocks, interpolate, parse


class Return(Exception):
    def __init__(self, value):
        self.value = value


class Record(dict):
    kind: str


OPS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": operator.truediv,
    "==": operator.eq,
    "!=": operator.ne,
    "<": operator.lt,
    ">": operator.gt,
    "<=": operator.le,
    ">=": operator.ge,
}


def show(v):
    if isinstance(v, list):
        return "[" + ", ".join(show(x) for x in v) + "]"
    if isinstance(v, sqlite3.Connection):
        raise TitusError("a database cannot be shown")
    if callable(v):
        return "<function>"
    return str(v)


def whole(v):
    if (
        not isinstance(v, Decimal)
        or not v.is_finite()
        or v != v.to_integral_value()
        or not -(2**63) <= v < 2**63
    ):
        raise TitusError("expected a 64-bit integer")
    return int(v)


def append(items, item):
    if not isinstance(items, list):
        raise TitusError("append needs a list")
    items.append(item)


def db_value(v):
    if isinstance(v, Decimal) and v.is_finite():
        return whole(v) if v == v.to_integral_value() else float(v)
    if type(v) is str:
        return v
    raise TitusError("SQL values must be numbers or texts")


def number(value):
    if not isinstance(value, (Decimal, str)):
        raise TitusError("expected a number or text")
    value = Decimal(value)
    if not value.is_finite():
        raise TitusError("expected a finite number")
    return value


class Runtime:
    def __init__(self, base):
        self.types = {}
        self.base = Path(base).resolve()
        self.allowed = {"database": set(), "read": set(), "key": set()}
        self.connections = {}
        self.cache = {}
        self.globals = {
            "len": lambda v: Decimal(len(v)),
            "append": append,
            "sum": lambda items: sum(items, Decimal(0)),
            "text": show,
            "range": lambda a, b: [Decimal(i) for i in range(whole(a), whole(b))],
            "number": number,
            "database": self.database,
            "read_lines": self.read_lines,
            "secret": Secret,
            "signing_keys": crypto.signing_keys,
            "sign": crypto.sign,
            "verify": crypto.verify,
            "encryption_keys": crypto.encryption_keys,
            "encrypt": crypto.encrypt,
            "decrypt": crypto.decrypt,
            "save_key": lambda name, key: crypto.save_key(self.path("key", name), key),
            "load_signing_keys": lambda name: crypto.load_key(self.path("key", name), crypto.DSA),
            "load_encryption_keys": lambda name: crypto.load_key(
                self.path("key", name), crypto.KEM
            ),
        }

    def resolve(self, kind, name):
        if not isinstance(name, str):
            raise TitusError("a path must be text")
        if kind == "key":
            return crypto.key_path(self.base, name)
        if kind == "database" and name == ":memory:":
            return name
        return (self.base / name).resolve()

    def path(self, kind, name):
        full = self.resolve(kind, name)
        for allowed in self.allowed[kind]:
            if full == allowed or (
                kind != "key"
                and isinstance(full, Path)
                and isinstance(allowed, Path)
                and allowed.is_dir()
                and allowed in full.parents
            ):
                return full
        raise TitusError(f'permission denied: add  allow {kind} "{name}"')

    def database(self, name):
        path = self.path("database", name)
        if path not in self.connections:
            con = sqlite3.connect(path)
            self.connections[path] = con
            con.execute("PRAGMA trusted_schema=OFF")
            con.set_authorizer(sql.authorize)
        return self.connections[path]

    def read_lines(self, name):
        return self.path("read", name).read_text(encoding="utf-8").splitlines()

    def lookup(self, name, env):
        if name in env:
            return env[name]
        if name in self.globals:
            return self.globals[name]
        raise TitusError(f"unknown name '{name}'")

    def expression(self, e, env):
        def visit(x):
            return self.expression(x, env)

        kind = e[0]
        if kind == "num":
            return Decimal(e[1])
        if kind == "bool":
            return e[1]
        if kind == "str":
            return "".join(
                part + (show(visit(value)) if value else "") for part, value in interpolate(e[1])
            )
        if kind == "list":
            return [visit(item) for item in e[1]]
        if kind == "var":
            return self.lookup(e[1], env)
        if kind == "field":
            record = visit(e[1])
            if not isinstance(record, dict) or e[2] not in record:
                raise TitusError(f"no field '{e[2]}'")
            return record[e[2]]
        if kind == "index":
            value, index = visit(e[1]), whole(visit(e[2]))
            if not isinstance(value, (list, str)) or index < 0 or index >= len(value):
                raise TitusError("index out of range")
            return value[index]
        if kind in ("call", "apply"):
            fn = self.lookup(e[1], env) if kind == "call" else visit(e[1])
            if not callable(fn):
                raise TitusError("this is not a function")
            return fn(*(visit(arg) for arg in e[2]))
        if kind == "un":
            value = visit(e[2])
            return (not value) if e[1] == "not" else -value
        op = e[1]
        left = visit(e[2])
        if op == "and":
            return left and visit(e[3])
        if op == "or":
            return left or visit(e[3])
        right = visit(e[3])
        if isinstance(left, Secret) or isinstance(right, Secret):
            raise TitusError("a secret cannot be used here")
        return OPS[op](left, right)

    def eval(self, toks, env):
        key = tuple(toks)
        if key not in self.cache:
            self.cache[key] = parse(toks)
        return self.expression(self.cache[key], env)

    def query(self, node, toks, env):
        con = self.eval(toks[:-1], env)
        if not isinstance(con, sqlite3.Connection):
            raise TitusError("sql needs a database")
        q = sql.prepare("\n".join(node["sql"]))
        params = [db_value(self.expression(tree, env)) for tree in q.params]
        with con:
            cur = con.execute(q.text, params)
            try:
                cols = [c[0] for c in cur.description or []]
                if len(cols) != len(set(cols)):
                    raise TitusError("SQL result needs unique column names")
                rows = [
                    {
                        k: Decimal(str(v)) if isinstance(v, (int, float)) else v
                        for k, v in zip(cols, r, strict=True)
                    }
                    for r in cur
                ]
                if any(v is None for r in rows for v in r.values()):
                    raise TitusError("database value is missing")
                return rows
            finally:
                cur.close()

    def value(self, node, toks, env):
        return (
            self.query(node, toks, env) if toks and toks[-1][1] == "sql" else self.eval(toks, env)
        )

    def block(self, nodes, env):
        skip_else = None
        for k, node in enumerate(nodes):
            t = node["t"]
            w = t[0][1]
            try:
                if w == "else":
                    if skip_else is None:
                        raise TitusError("'else' without 'if'")
                    if not skip_else:
                        self.block(node["body"], env)
                    skip_else = None
                    continue
                skip_else = None
                if w == "allow":
                    kind = t[1][1]
                    self.allowed[kind].add(self.resolve(kind, t[2][1][1:-1]))
                elif w == "type" and len(t) == 2:
                    self.declare(node)
                elif w == "function":
                    self.define(node, env)
                elif w == "if":
                    cond = bool(self.eval(t[1:], env))
                    skip_else = cond
                    if cond:
                        self.block(node["body"], env)
                elif w == "for":
                    if len(t) < 5 or t[1][1] != "each" or t[3][1] != "in":
                        raise TitusError("use: for each x in list")
                    for item in self.value(node, t[4:], env):
                        env[t[2][1]] = item
                        self.block(node["body"], env)
                elif w == "return":
                    raise Return(self.value(node, t[1:], env))
                elif w == "try":
                    nxt = nodes[k + 1] if k + 1 < len(nodes) else None
                    if not nxt or nxt["t"][0][1] != "catch":
                        raise TitusError("'try' needs 'catch'")
                    try:
                        self.block(node["body"], env)
                    except (
                        TitusError,
                        sqlite3.Error,
                        OSError,
                        ArithmeticError,
                        TypeError,
                        ValueError,
                        IndexError,
                    ) as ex:
                        env[nxt["t"][1][1]] = str(ex)
                        self.block(nxt["body"], env)
                elif w == "catch":
                    pass
                elif w == "print":
                    if (
                        len(t) > 2
                        and t[1][1] == "("
                        and t[-1][1] == ")"
                        and "," in [p[1] for p in t]
                    ):
                        tree = parse([("name", "_print")] + t[1:])
                        if tree[:2] == ("call", "_print"):
                            print(*(show(self.expression(x, env)) for x in tree[2]))
                            continue
                    print(show(self.value(node, t[1:], env)))
                elif len(t) > 1 and t[1][1] == "=":
                    env[w] = self.value(node, t[2:], env)
                elif any(v == "=" for _, v in t):
                    k = [v for _, v in t].index("=")
                    if k < 3 or t[k - 2][1] != ".":
                        raise TitusError("cannot assign to this")
                    record, field = self.eval(t[: k - 2], env), t[k - 1][1]
                    if not isinstance(record, Record) or field not in record:
                        raise TitusError(f"no field '{field}'")
                    value = self.value(node, t[k + 1 :], env)
                    self.check(value, self.types[record.kind][field])
                    record[field] = value
                else:
                    self.value(node, t, env)
            except (Return, TitusError) as ex:
                if isinstance(ex, TitusError) and not str(ex).startswith("line "):
                    raise TitusError(f"line {node['n']}: {ex}") from ex
                raise
            except (
                TypeError,
                ValueError,
                OSError,
                ArithmeticError,
                IndexError,
                sqlite3.Error,
                RecursionError,
            ) as ex:
                raise TitusError(f"line {node['n']}: {ex}") from ex

    def check(self, value, spec):
        if spec[0] == "list":
            ok = isinstance(value, list)
            if ok:
                for x in value:
                    self.check(x, spec[2:])
        elif spec[0] in ("number", "text", "bool"):
            ok = type(value) is {"number": Decimal, "text": str, "bool": bool}[spec[0]]
        else:
            ok = isinstance(value, Record) and value.kind == spec[0]
        if not ok:
            raise TitusError(f"expected {' '.join(spec)}")

    def declare(self, node):
        name = node["t"][1][1]
        fields = {field["t"][0][1]: [v for _, v in field["t"][2:]] for field in node["body"]}
        for spec in fields.values():
            if spec[-1] not in ("number", "text", "bool") and spec[-1] not in self.types:
                raise TitusError(f"unknown type '{spec[-1]}' (a type cannot contain itself)")
        if name in self.globals:
            raise TitusError("duplicate or reserved name")
        self.types[name] = fields

        def build(*args):
            if len(args) != len(fields):
                raise TitusError(f"{name} expects {len(fields)} value(s)")
            for value, spec in zip(args, fields.values(), strict=True):
                self.check(value, spec)
            record = Record(zip(fields, args, strict=True))
            record.kind = name
            return record

        self.globals[name] = build

    def define(self, node, env):
        names = [v for k, v in node["t"][1:] if k == "name"]
        name, params = names[0], names[1:]
        if name in env:
            raise TitusError("duplicate or reserved name")

        def fn(*args):
            if len(args) != len(params):
                raise TitusError(f"{name} expects {len(params)} value(s)")
            local = {**env, **dict(zip(params, args, strict=True))}
            try:
                self.block(node["body"], local)
            except Return as r:
                return r.value

        env[name] = fn


def run(source, base="."):
    runtime = Runtime(base)
    try:
        runtime.block(blocks(source), runtime.globals)
    except RecursionError:
        raise TitusError("too much recursion") from None
    finally:
        for con in runtime.connections.values():
            con.close()
