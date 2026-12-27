"""Lower the dynamic TITUS profile to CPython instructions in a local zip application."""

import importlib.util
import marshal
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from . import sql
from .packages import expand
from .syntax import TitusError, interpolate, parse

MODULES = (
    "__init__",
    "_version",
    "syntax",
    "interpreter",
    "packages",
    "crypto",
    "sql",
    "data",
    "values",
    "network",
    "hosted",
)


def values(trees):
    return ", ".join(expression(tree) for tree in trees)


def expression(tree):
    """Emit only fixed operations. All TITUS strings and identifiers are data literals."""
    kind = tree[0]
    if kind == "num":
        return f"Decimal({tree[1]!r})"
    if kind == "bool":
        return repr(tree[1])
    if kind == "var":
        return f"rt.lookup({tree[1]!r},e)"
    if kind == "str":
        parts = []
        for part, value in interpolate(tree[1]):
            if part:
                parts.append(repr(part))
            if value:
                parts.append(f"show({expression(value)})")
        return "''.join([" + ", ".join(parts) + "])"
    if kind == "list":
        return f"[{values(tree[1])}]"
    if kind == "field":
        return f"rt.field({expression(tree[1])},{tree[2]!r})"
    if kind == "index":
        return f"rt.index({expression(tree[1])},{expression(tree[2])})"
    if kind in ("call", "apply"):
        fn = expression(("var", tree[1]) if kind == "call" else tree[1])
        args = tree[2]
        if (
            kind == "call"
            and tree[1] == "sum"
            and len(args) == 1
            and args[0][:2] == ("call", "range")
        ):
            return f"rt.sum_of_range({fn},rt.lookup('range',e),{values(args[0][2])})"
        return f"rt.callable({fn})({values(args)})"
    if kind == "un":
        prefix = "not " if tree[1] == "not" else "-"
        return f"({prefix}{expression(tree[2])})"
    if kind == "op":
        op = tree[1]
        left, right = expression(tree[2]), expression(tree[3])
        if op in ("and", "or"):
            return f"({left} {op} {right})"
        return f"rt.operator({op!r},{left},{right})"
    raise TitusError("unsupported bytecode expression")


def value(node, tokens):
    if tokens and tokens[-1][1] == "sql":
        handle = expression(parse(tokens[:-1]))
        statement = sql.prepare("\n".join(node["sql"]))
        return f"rt.select({handle},{statement.text!r},[{values(statement.params)}])"
    return expression(parse(tokens))


class Generator:
    def __init__(self):
        self.lines = [
            "from decimal import Decimal",
            "from titus.hosted import start",
            "from titus.interpreter import show",
            "from titus.syntax import TitusError",
            "def main(rt,e):",
            "    pass",
        ]
        self.index = 0

    def block(self, nodes, depth=1):
        for node in nodes:
            try:
                self.instruction(node, depth)
            except TitusError as error:
                if str(error).startswith("line "):
                    raise
                raise TitusError(f"line {node['n']}: {error}") from None

    def instruction(self, node, depth):
        self.index += 1
        ident = self.index
        t = node["t"]
        w = t[0][1]
        prefix = "    " * depth

        def emit(s):
            self.lines.append(prefix + s)

        if w == "try":
            emit("try:")
            self.block(node["body"], depth + 1)
            return
        if w == "catch":
            emit("except TitusError as caught:")
            emit(f"    e[{t[1][1]!r}]=str(caught)")
            self.block(node["body"], depth + 1)
            return
        if w == "else":
            emit("else:")
            self.block(node["body"], depth + 1)
            return
        emit(f"with rt.at({node['n']}):")
        prefix += "    "
        if w == "if":
            emit(f"condition{ident}=bool({value(node, t[1:])})")
            prefix = prefix[:-4]
            emit(f"if condition{ident}:")
            self.block(node["body"], depth + 1)
        elif w == "for":
            tree = None if t[-1][1] == "sql" else parse(t[4:])
            if tree and tree[:2] == ("call", "range"):
                seq = f"rt.iter_range(rt.lookup('range',e),{values(tree[2])})"
            else:
                seq = value(node, t[4:])
            emit(f"for e[{t[2][1]!r}] in {seq}:")
            self.block(node["body"], depth + 2)
        elif "once" in node:
            steps = []
            for child in node["body"]:
                q = child["prepared"]
                steps.append(f"({child['n']},{q.text!r},[{values(q.params)}])")
            name = node["receipt"]
            result = f"e[{name!r}]=" if name else ""
            emit(
                f"{result}rt.commit_once({values(node['once'])},[{','.join(steps)}],{name is not None})"
            )
        elif w == "allow":
            emit(f"rt.permit({t[1][1]!r},{t[2][1][1:-1]!r})")
        elif w == "type":
            desc = {"t": t, "body": [{"t": f["t"]} for f in node["body"]]}
            emit(f"rt.declare({desc!r})")
        elif w == "function":
            name, *params = [v for k, v in t[1:] if k == "name"]
            emit(f"def fn{ident}(e):")
            self.block(node["body"], depth + 2)
            emit(f"rt.register(e,{name!r},{params!r},fn{ident})")
        elif w == "return":
            emit("return " + value(node, t[1:]))
        elif w == "print":
            if len(t) > 2 and t[1][1] == "(" and t[-1][1] == ")" and "," in [p[1] for p in t]:
                tree = parse([("name", "_print")] + t[1:])
                if tree[:2] == ("call", "_print"):
                    emit(f"print(*map(show,[{values(tree[2])}]))")
                    return
            emit(f"print(show({value(node, t[1:])}))")
        elif t[1:2] == [("op", "=")]:
            emit(f"e[{w!r}]=" + value(node, t[2:]))
        elif ("op", "=") in t:
            i = t.index(("op", "="))
            target = parse(t[:i])
            if target[0] != "field":
                raise TitusError("cannot assign to this")
            emit(f"rt.update({expression(target[1])},{target[2]!r},{value(node, t[i + 1 :])})")
        else:
            emit(value(node, t))


def compile_program(source, base):
    gen = Generator()
    gen.block(expand(source, base))
    try:
        return compile(
            "\n".join(gen.lines) + "\nstart(main)\n",
            "<TITUS>",
            "exec",
            dont_inherit=True,
            optimize=0,
        )
    except (SyntaxError, RecursionError, ValueError) as exc:
        raise TitusError("cannot emit this expression on the selected Python runtime") from exc


def build_bytecode(path, output=None):
    if sys.implementation.name != "cpython":
        raise TitusError("bytecode builds require CPython")
    src = Path(path).absolute()
    if src.suffix != ".titus":
        raise TitusError("expected a .titus source file")
    dest = Path(output).absolute() if output else src.with_suffix(".pyz")
    if dest.exists() or dest.is_symlink():
        raise TitusError("output exists, choose another name")
    code = compile_program(src.read_text(encoding="utf-8"), src.parent)
    tag = sys.implementation.cache_tag
    launch = f"""import sys
if sys.implementation.cache_tag != {tag!r}:
    raise SystemExit("TITUS • this program requires {tag}")
import _titus_app
"""
    with TemporaryDirectory(dir=dest.parent) as tmp:
        package = Path(tmp) / "app.pyz"
        with ZipFile(package, "w") as archive:

            def add(name, raw):
                archive.writestr(ZipInfo(name), raw, compress_type=ZIP_DEFLATED)

            add("__main__.py", launch)
            add("_titus_app.pyc", importlib.util.MAGIC_NUMBER + bytes(12) + marshal.dumps(code))
            for mod in MODULES:
                add(f"titus/{mod}.py", Path(__file__).with_name(mod + ".py").read_bytes())
        os.link(package, dest)
    return str(dest)
