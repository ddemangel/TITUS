"""Reference runtime. A run owns its connections and its expression cache."""

import operator
import sqlite3
from decimal import Decimal, getcontext
from pathlib import Path

from .packages import expand
from .syntax import (
    DATA_FUNCTIONS,
    KEY_FUNCTIONS,
    NET_FUNCTIONS,
    PERMISSIONS,
    TitusError,
    interpolate,
    parse,
)
from .values import Secret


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
    # Native integers have one zero. Keep the sign and scale of explicit decimals.
    if isinstance(v, Decimal) and v.is_zero() and v.as_tuple().exponent == 0:
        return "0"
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


def range_total(start, end):
    """Match Decimal accumulation, including custom contexts when rounding matters."""
    lo, hi = whole(start), whole(end)
    if lo >= hi:
        return Decimal(0)
    total = (hi - lo) * (lo + hi - 1) // 2
    minimum = lo * (1 - lo) // 2 if lo < 0 < hi else 0
    size = len(str(max(abs(total), abs(minimum), abs(lo), abs(hi - 1))))
    ctx = getcontext()
    if size <= ctx.prec and ctx.Emax >= size - 1 and not ctx.clamp:
        return Decimal(total)
    return sum(map(Decimal, range(lo, hi)), Decimal(0))


def execute_query(con, statement, params):
    """SQL result conversion is shared by the interpreter and compiled bytecode."""
    if not isinstance(con, sqlite3.Connection):
        raise TitusError("sql needs a database")
    with con:
        cur = con.execute(statement, params)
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


class Runtime:
    def __init__(self, base):
        self.types = {}
        self.base = Path(base).resolve()
        self.allowed = {kind: set() for kind in PERMISSIONS}
        self.network = None
        self.extensions = {}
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
        }

        self.range_fn = self.globals["range"]
        self.sum_fn = self.globals["sum"]

    def iter_range(self, fn, *args):
        if fn is self.range_fn and len(args) == 2:
            return map(Decimal, range(whole(args[0]), whole(args[1])))
        if not callable(fn):
            raise TitusError("this is not a function")
        return fn(*args)

    def iterate(self, node, toks, env):
        if toks and toks[-1][1] == "sql":
            return self.query(node, toks, env)
        key = tuple(toks)
        if key not in self.cache:
            self.cache[key] = parse(toks)
        tree = self.cache[key]
        if tree[:2] == ("call", "range"):
            fn = self.lookup("range", env)
            return self.iter_range(fn, *(self.expression(v, env) for v in tree[2]))
        return self.expression(tree, env)

    def sum_of_range(self, total, series, *args):
        if total is self.sum_fn and series is self.range_fn and len(args) == 2:
            return range_total(*args)
        return total(series(*args))

    def crypto_functions(self):
        from . import crypto

        return {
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
        if kind in ("network", "listen"):
            from .network import address

            return address(name, declaration=True, listen=kind == "listen")[0]
        if kind == "write":
            path = self.base / name
            if path.is_symlink() or not path.name or path.name in (".", ".."):
                raise TitusError("expected an explicit output file, no symlinks")
            return path.parent.resolve() / path.name
        if kind == "key":
            from .crypto import key_path

            return key_path(self.base, name)
        if kind == "database" and name == ":memory:":
            return name
        return (self.base / name).resolve()

    def path(self, kind, name):
        full = self.resolve(kind, name)
        for allowed in self.allowed[kind]:
            if full == allowed or (
                kind in ("database", "read")
                and isinstance(full, Path)
                and isinstance(allowed, Path)
                and allowed.is_dir()
                and allowed in full.parents
            ):
                return full
        raise TitusError(f'permission denied: add  allow {kind} "{name}"')

    def database(self, name):
        from . import sql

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
        if name in KEY_FUNCTIONS:
            if name not in self.extensions:
                self.extensions.update(self.crypto_functions())
            return self.extensions[name]
        if name in DATA_FUNCTIONS or name in NET_FUNCTIONS:
            if name not in self.extensions:
                if name in DATA_FUNCTIONS:
                    from .data import functions

                    self.extensions.update(functions(self))
                else:
                    from .network import Network

                    self.network = Network(self)
                    self.extensions.update(self.network.functions())
            return self.extensions[name]
        from difflib import get_close_matches

        match = get_close_matches(
            name,
            set(env) | self.globals.keys() | KEY_FUNCTIONS | DATA_FUNCTIONS | NET_FUNCTIONS,
            1,
            0.78,
        )
        hint = f", did you mean '{match[0]}'?" if match else ""
        raise TitusError(f"unknown name '{name}'{hint}")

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
            value, index = visit(e[1]), visit(e[2])
            if isinstance(value, dict) and isinstance(index, str):
                if index not in value:
                    raise TitusError("missing field")
                return value[index]
            index = whole(index)
            if not isinstance(value, (list, str)) or index < 0 or index >= len(value):
                raise TitusError("index out of range")
            return value[index]
        if kind in ("call", "apply"):
            fn = self.lookup(e[1], env) if kind == "call" else visit(e[1])
            if not callable(fn):
                raise TitusError("this is not a function")
            if (
                kind == "call"
                and e[1] == "sum"
                and len(e[2]) == 1
                and e[2][0][:2] == ("call", "range")
            ):
                return self.sum_of_range(
                    fn, self.lookup("range", env), *(visit(a) for a in e[2][0][2])
                )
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

    def once(self, node, env):
        from .sql import apply_once

        con, scope, request = (self.expression(x, env) for x in node["once"])
        if not isinstance(con, sqlite3.Connection):
            raise TitusError("once expects a database")
        plan = []
        for child in node["body"]:
            query = child["prepared"]
            args = [db_value(self.expression(tree, env)) for tree in query.params]
            plan.append((child["n"], query.text, args))
        target = node["receipt"]
        status = apply_once(con, scope, request, plan, capture=target is not None)
        if target:
            env[target] = status

    def query(self, node, toks, env):
        from . import sql

        con = self.eval(toks[:-1], env)
        if not isinstance(con, sqlite3.Connection):
            raise TitusError("sql needs a database")
        # A node belongs to this run. Reuse its syntax, never a cursor or a bound value.
        if "prepared" not in node:
            node["prepared"] = sql.prepare("\n".join(node["sql"]))
        q = node["prepared"]
        params = [db_value(self.expression(tree, env)) for tree in q.params]
        return execute_query(con, q.text, params)

    def close(self):
        if self.network:
            self.network.close()
        for con in self.connections.values():
            con.close()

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
                if "once" in node:
                    self.once(node, env)
                elif w == "allow":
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
                    for item in self.iterate(node, t[4:], env):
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
        runtime.block(expand(source, runtime.base), runtime.globals)
    except RecursionError:
        raise TitusError("too much recursion") from None
    finally:
        runtime.close()
