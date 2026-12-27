"""Portable sources. Translate syntax trees without running the input or importing its modules."""

import ast
import hashlib
import json
import keyword
import shutil
import tempfile
from pathlib import Path

from . import sql, syntax
from .syntax import TitusError

EXT = {"python": ".py", "rust": ".rs", "titus": ".titus"}
CALLS = {
    "signing_keys": ((), "author"),
    "encryption_keys": ((), "recipient"),
    "sign": (("str", "author_key"), "str"),
    "verify": (("str", "str", "str"), "bool"),
    "encrypt": (("str", "str"), "str"),
    "decrypt": (("str", "recipient_key"), "str"),
}
RESERVED = (
    set(
        "as break const continue crate dyn enum extern fn impl in let loop match mod move mut pub ref return self Self static struct super trait type unsafe use where while async await abstract become box do final macro override priv typeof unsized virtual yield try gen union true false main access sql val field statement count join characters title str Ok Result Box Access".split()
    )
    | set(CALLS)
    | syntax.BUILTINS
    | syntax.WORDS
    | {"once", "file_sha256", "__file__"}
)
LIMIT = 2**63 - 1


def error(message):
    raise TitusError("portable profile: " + message)


def require(condition, message):
    if not condition:
        error(message)


def name_ok(name):
    require(
        syntax.identifier(name)
        and not name.startswith("_")
        and name not in RESERVED
        and not keyword.iskeyword(name),
        f"reserved or unsupported name {name!r}",
    )


def quoted(value):
    require(value.isprintable() or value == "", "only printable single-line text is supported")
    return json.dumps(value, ensure_ascii=False)


def literal(value):
    quoted(value)
    return '"' + value.replace('"', '""').replace("{", "{{").replace("}", "}}") + '"'


def fixed(tree):
    require(tree[0] == "str", "expected literal text")
    parts = list(syntax.interpolate(tree[1]))
    require(
        all(v is None for _, v in parts),
        "use explicit concatenation instead of string interpolation",
    )
    return "".join(p for p, _ in parts)


def portable_name(kind, name):
    require(
        (kind == "database" and name == ":memory:")
        or (
            kind == "read"
            and name not in ("", ".", "..")
            and not any(c in name for c in '/\\:"{}')
            and Path(name).name == name
        ),
        "only :memory: databases and named, adjacent input files are supported",
    )


class Writer:
    def __init__(self, rust):
        self.rust = rust
        self.names = {}
        self.permissions = set()
        self.imports = set()
        self.lines = []
        self.depth = int(rust)
        self.has_access = False

    def write(self, line, stmt=True):
        self.lines.append("    " * self.depth + line + (";" if self.rust and stmt else ""))

    def use(self, name):
        self.imports.add(name)
        return name

    def string(self, s):
        return quoted(s)

    def bind(self, name, kind, code):
        name_ok(name)
        require(name not in self.names, f"{name} already defined. Use a fresh binding")
        self.names[name] = kind
        anno = ": i64" if self.rust and kind == "int" else ""
        self.write(("let " if self.rust else "") + name + anno + " = " + code)

    def arg(self, item):
        return "&" + item if self.rust else item

    def value(self, t):
        tag = t[0]
        if tag == "num":
            require(
                t[1].isascii() and t[1].isdecimal() and len(t[1]) <= 19 and int(t[1]) <= LIMIT,
                "expected a signed 64-bit integer",
            )
            return str(int(t[1])) + ("i64" if self.rust else ""), "int"
        if tag == "str":
            return self.string(fixed(t)), "str"
        if tag == "bool":
            return self.boolean(t[1]), "bool"
        if tag == "var":
            require(t[1] in self.names, f"unknown binding {t[1]}")
            return t[1], self.names[t[1]]
        if tag == "un":
            a, k = self.value(t[2])
            require((t[1], k) in (("-", "int"), ("not", "bool")), "invalid unary operand")
            return "(" + ("-" if k == "int" else "!" if self.rust else "not ") + f"({a}))", k
        if tag == "op":
            a, k = self.value(t[2])
            b, right_type = self.value(t[3])
            op = t[1]
            require(
                k == right_type and k in ("int", "str", "bool"),
                "mixed operands or unsupported values",
            )
            if op == "+" and k == "str":
                if self.rust:
                    return self.use("join") + f"(&{a}, &{b})", "str"
                return f"({a} + {b})", "str"
            if op in ("+", "-", "*"):
                require(k == "int", "arithmetic needs integers")
                return f"({a} {op} {b})", "int"
            if op in ("and", "or"):
                require(k == "bool", "logical operands need booleans")
                if self.rust:
                    op = {"and": "&&", "or": "||"}[op]
            else:
                require(
                    op in ("==", "!=") or (k == "int" and op in ("<", ">", "<=", ">=")),
                    "unsupported comparison or division",
                )
            return f"({a} {op} {b})", "bool"
        if tag == "index":
            a, k = self.value(t[1])
            idx, i = self.value(t[2])
            require(
                k == "rows" and i == "int" and t[2][0] == "num", "expected a constant row index"
            )
            return f"{a}[{idx.removesuffix('i64')}]", "row"
        if tag == "field":
            a, k = self.value(t[1])
            field = t[2]
            if k == "row":
                return self.use(
                    "field"
                ) + f"({self.arg(a)}, {quoted(field)})" + self.fallible, "display"
            require(
                k in ("author", "recipient") and field in ("public", "private"), "unsupported field"
            )
            return a + "." + field, "str" if field == "public" else k + "_key"
        if tag == "call":
            name, args = t[1], t[2]
            if name in ("database", "file_sha256"):
                require(len(args) == 1, "one literal resource is required")
                name0 = fixed(args[0])
                kind = "database" if name == "database" else "read"
                require((kind, name0) in self.permissions, "missing explicit allow " + kind)
                return "access." + name + "(" + quoted(
                    name0
                ) + ")" + self.fallible, "db" if kind == "database" else "str"
            if name in ("len", "text"):
                require(len(args) == 1, "one argument is required")
                a, k = self.value(args[0])
                if name == "len":
                    require(k in ("rows", "str"), "len needs text or rows")
                    fn = self.use("characters" if k == "str" else "count") if self.rust else "len"
                    return f"{fn}({self.arg(a)})", "int"
                require(k in ("str", "int"), "text needs text or an integer")
                return (self.use("text") + f"(&{a})" if self.rust else f"str({a})"), "str"
            require(name in CALLS, f"unsupported call {name}")
            expected, result = CALLS[name]
            values = [self.value(arg) for arg in args]
            require(tuple(k for _, k in values) == expected, f"invalid arguments for {name}")
            return self.use(name) + "(" + ", ".join(self.arg(v) for v, _ in values) + ")" + (
                self.fallible if expected else ""
            ), result
        error(f"unsupported expression {tag}")

    @property
    def fallible(self):
        return "?" if self.rust else ""

    def boolean(self, v):
        return str(v).lower() if self.rust else str(v)

    def statement(self, q):
        require(
            "\n" not in q.text
            and q.text == q.text.strip()
            and q.text.count("?") == len(q.params)
            and "__titus_once_v1" not in q.text.lower(),
            "use one SQL line without reserved receipt names or literal question marks",
        )
        params = []
        for param in q.params:
            v, k = self.value(param)
            require(param[0] == "var" and k in ("int", "str"), "bind named integers or texts")
            params.append(f"val(&{v})" if self.rust else v)
        return quoted(q.text) + ", " + self.arg("[" + ", ".join(params) + "]")

    def block(self, nodes):
        for node in nodes:
            try:
                self.node(node)
            except TitusError as exc:
                if str(exc).startswith("line "):
                    raise
                raise TitusError(f"line {node['n']}: {exc}") from None

    def node(self, n):
        t = n["t"]
        head = t[0][1]
        if head == "allow":
            require(
                self.depth == int(self.rust) and (not self.lines or self.has_access),
                "place permissions at the top of the file",
            )
            kind = t[1][1]
            name = t[2][1][1:-1]
            portable_name(kind, name)
            self.permissions.add((kind, name))
            self.use("Access")
            if not self.has_access:
                self.write(
                    "let mut access = Access::default()"
                    if self.rust
                    else "access = Access(__file__)"
                )
                self.has_access = True
            self.write(f"access.allow({quoted(kind)}, {quoted(name)})" + self.fallible)
            return
        if head in ("if", "else", "for"):
            saved = self.names.copy()
            if head == "for":
                e = syntax.parse(t[4:])
                require(
                    e[:2] == ("call", "range") and len(e[2]) == 2, "loops use range(start, end)"
                )
                a, k = self.value(e[2][0])
                b, right_type = self.value(e[2][1])
                require(k == right_type == "int", "range bounds must be integers")
                var = t[2][1]
                name_ok(var)
                require(var not in self.names, "loop variable already in use")
                self.names[var] = "int"
                line = f"for {var} in " + (f"{a}..{b}" if self.rust else f"range({a}, {b})")
            elif head == "if":
                cond, k = self.value(syntax.parse(t[1:]))
                require(k == "bool", "if needs a boolean")
                if self.rust and cond.startswith("(") and cond.endswith(")"):
                    cond = cond[1:-1]
                line = "if " + cond
            else:
                line = "else"
                if self.rust:
                    self.lines.pop()
                    line = "} else"
            self.write(line + (" {" if self.rust else ":"), False)
            self.depth += 1
            self.block(n["body"])
            self.depth -= 1
            if self.rust:
                self.write("}", False)
            self.names = saved
            return
        if head == "ensure":
            call = syntax.parse(t)
            require(
                call[:2] == ("call", "ensure") and len(call[2]) == 2,
                "ensure expects a boolean and a message",
            )
            condition, kind = self.value(call[2][0])
            require(kind == "bool", "ensure needs a boolean")
            message = quoted(fixed(call[2][1]))
            if self.rust and condition.startswith("(") and condition.endswith(")"):
                condition = condition[1:-1]
            self.write(f"{self.use('ensure')}({condition}, {message})" + self.fallible)
            return
        if head == "print":
            a, k = self.value(syntax.parse(t[1:]))
            require(
                k in ("bool", "int", "str", "display"), "only public scalar values can be printed"
            )
            if k == "int" and self.rust and a.startswith("(") and a.endswith(")"):
                a = a[1:-1]
            if self.rust and k == "bool":
                a = self.use("title") + (
                    a if a.startswith("(") and a.endswith(")") else "(" + a + ")"
                )
            self.write('println!("{}", ' + a + ")" if self.rust else "print(" + a + ")")
            return
        if "once" in n:
            db, scope, request = (self.value(x) for x in n["once"])
            require(
                (db[1], scope[1], request[1]) == ("db", "str", "str"),
                "once requires a database and two texts",
            )
            writes = [
                self.use("statement") + "(" + self.statement(child["prepared"]) + ")"
                for child in n["body"]
            ]
            result = n["receipt"]
            indent = "    " * self.depth
            lines = ",\n" + indent + "    "
            steps = self.arg("[\n" + indent + "    " + lines.join(writes) + ",\n" + indent + "]")
            parts = [self.arg(x[0]) for x in (db, scope, request)] + [
                steps,
                self.boolean(result is not None),
            ]
            call = self.use("once") + "(" + ", ".join(parts) + ")" + self.fallible
            if result:
                self.bind(result, "str", call)
            else:
                self.write(call)
            return
        assigned = t[1:2] == [("op", "=")]
        rest = t[2:] if assigned else t
        if n["sql"]:
            require(
                len(rest) == 2 and self.names.get(rest[0][1]) == "db", "SQL needs a named database"
            )
            q = sql.prepare("\n".join(n["sql"]))
            require((q.verb == "select") == assigned, "assign a SELECT and leave writes unassigned")
            code = (
                self.use("sql")
                + "("
                + self.arg(rest[0][1])
                + ", "
                + self.statement(q)
                + ")"
                + self.fallible
            )
            if assigned:
                self.bind(head, "rows", code)
            else:
                self.write(code)
            return
        require(assigned and not n["body"], f"unsupported statement {head}")
        tree = syntax.parse(rest)
        v, k = self.value(tree)
        require(
            k not in ("row", "display", "author_key", "recipient_key")
            and not (tree[0] in ("var", "field") and k not in ("int", "bool")),
            "use direct access, no aliases of owned values",
        )
        self.bind(head, k, v)

    def render(self, src):
        self.block(syntax.blocks(src))
        require(self.lines, "no portable statements")
        lines = []
        if self.rust:
            if self.imports:
                lines += [
                    "use titus_port::*;",
                    "",
                    "fn main() -> Result<(), Box<dyn std::error::Error>> {",
                ]
                self.lines.append("    Ok(())")
            else:
                lines.append("fn main() {")
            return "\n".join(lines + self.lines + ["}", ""])
        if self.imports:
            lines += ["from titus.portable import " + ", ".join(sorted(self.imports)), ""]
        if self.has_access:
            self.lines.append("access.close()")
        return "\n".join(lines + self.lines + [""])


def simple_name(node):
    require(isinstance(node, ast.Name), "a plain binding is required")
    name_ok(node.id)
    return node.id


def const_text(node):
    require(
        isinstance(node, ast.Constant) and type(node.value) is str, "a fixed string is required"
    )
    quoted(node.value)
    return node.value


def is_call(node, name):
    return isinstance(node, ast.Call) and not node.keywords and ast.unparse(node.func) == name


def params(query, args):
    sql_text = const_text(query)
    require(
        isinstance(args, ast.List) and not any(ch in sql_text for ch in "{}"),
        "explicit SQL parameter list required",
    )
    names = [simple_name(v) for v in args.elts]
    chunks = sql_text.split("?")
    require(len(chunks) == len(names) + 1, "SQL binding count differs")
    text = chunks[0] + "".join("{" + v + "}" + s for v, s in zip(names, chunks[1:], strict=True))
    require(sql.prepare(text).text == sql_text and text == text.strip(), "SQL text would change")
    return text


def as_titus(node):
    if isinstance(node, ast.Name):
        return simple_name(node)
    if isinstance(node, ast.Constant):
        if type(node.value) is str:
            return literal(node.value)
        if type(node.value) is bool:
            return str(node.value).lower()
        if type(node.value) is int:
            return str(node.value)
    if isinstance(node, ast.Attribute) and node.attr in ("public", "private"):
        return simple_name(node.value) + "." + node.attr
    if (
        isinstance(node, ast.Subscript)
        and isinstance(node.slice, ast.Constant)
        and type(node.slice.value) is int
    ):
        return simple_name(node.value) + "[" + str(node.slice.value) + "]"
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.Not)):
        return (
            ("-" if isinstance(node.op, ast.USub) else "not ") + "(" + as_titus(node.operand) + ")"
        )
    if isinstance(node, ast.BinOp):
        op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}.get(type(node.op))
        require(op is not None, "unsupported arithmetic")
        return f"({as_titus(node.left)} {op} {as_titus(node.right)})"
    if isinstance(node, ast.Compare) and len(node.ops) == 1:
        op = {
            ast.Lt: "<",
            ast.LtE: "<=",
            ast.Gt: ">",
            ast.GtE: ">=",
            ast.Eq: "==",
            ast.NotEq: "!=",
        }.get(type(node.ops[0]))
        require(op is not None, "unknown comparison")
        return f"({as_titus(node.left)} {op} {as_titus(node.comparators[0])})"
    if isinstance(node, ast.BoolOp):
        op = " and " if isinstance(node.op, ast.And) else " or "
        return "(" + op.join(as_titus(x) for x in node.values) + ")"
    if isinstance(node, ast.Call) and not node.keywords:
        args = node.args
        if is_call(node, "field") and len(args) == 2:
            name = const_text(args[1])
            require(syntax.identifier(name), "expected a result column")
            return as_titus(args[0]) + "." + name
        name = ast.unparse(node.func)
        require(
            name in set(CALLS) | {"str", "len", "range", "access.database", "access.file_sha256"},
            f"unsupported call {name}",
        )
        name = "text" if name == "str" else name.removeprefix("access.")
        return name + "(" + ", ".join(map(as_titus, args)) + ")"
    error(f"unsupported expression {type(node).__name__}")


def py_block(body, depth=0):
    out = []
    prefix = "  " * depth
    for node in body:
        try:
            if isinstance(node, ast.If):
                out.append(prefix + "if " + as_titus(node.test))
                out.extend(py_block(node.body, depth + 1))
                if node.orelse:
                    out.append(prefix + "else")
                    out.extend(py_block(node.orelse, depth + 1))
                continue
            if isinstance(node, ast.For) and not node.orelse:
                out.append(
                    prefix + "for each " + simple_name(node.target) + " in " + as_titus(node.iter)
                )
                out.extend(py_block(node.body, depth + 1))
                continue
            target = ""
            if isinstance(node, ast.Assign) and len(node.targets) == 1:
                target = simple_name(node.targets[0]) + " = "
            elif not isinstance(node, ast.Expr):
                error(f"unsupported statement {type(node).__name__}")
            v = node.value
            if is_call(v, "sql") and len(v.args) == 3:
                db, q, values = v.args
                out.extend(
                    [prefix + target + simple_name(db) + " sql", prefix + "  " + params(q, values)]
                )
            elif is_call(v, "once") and len(v.args) == 5:
                db, scope, rid, writes, capture = v.args
                require(
                    isinstance(capture, ast.Constant)
                    and capture.value is bool(target)
                    and isinstance(writes, ast.List)
                    and writes.elts,
                    "once capture or writes are invalid",
                )
                out.append(
                    prefix + target + "once(" + ", ".join(map(as_titus, [db, scope, rid])) + ")"
                )
                for write in writes.elts:
                    require(
                        is_call(write, "statement") and len(write.args) == 2,
                        "expected an explicit prepared statement",
                    )
                    out.extend(
                        [
                            prefix + "  " + simple_name(db) + " sql",
                            prefix + "    " + params(*write.args),
                        ]
                    )
            elif target:
                out.append(prefix + target + as_titus(v))
            elif is_call(v, "access.allow") and len(v.args) == 2:
                kind, name = map(const_text, v.args)
                portable_name(kind, name)
                out.append(prefix + "allow " + kind + " " + literal(name))
            elif is_call(v, "ensure") and len(v.args) == 2:
                cond, message = v.args
                out.append(prefix + f"ensure({as_titus(cond)}, {literal(const_text(message))})")
            elif is_call(v, "print") and len(v.args) == 1:
                out.append(prefix + "print " + as_titus(v.args[0]))
            else:
                error("expected print(value) or a portable API call")
        except TitusError as exc:
            if str(exc).startswith("line "):
                raise
            raise TitusError(f"line {node.lineno}: {exc}") from None
    return out


def python_input(src, *, rust=False):
    parsed = ast.parse(src)
    body = parsed.body.copy()
    imports = set()
    if body and isinstance(body[0], ast.ImportFrom):
        imp = body.pop(0)
        require(
            imp.module == "titus.portable"
            and not imp.level
            and all(not n.asname for n in imp.names),
            "only named titus.portable imports",
        )
        imports = {n.name for n in imp.names}
    access = bool(body and ast.unparse(body[0]) == "access = Access(__file__)")
    if access:
        body.pop(0)
        require(
            body and ast.unparse(body.pop()) == "access.close()", "close portable access at the end"
        )
    result = "\n".join(py_block(body)) + "\n"
    if not rust:
        check = Writer(False)
        check.render(result)
        require(
            check.imports == imports and check.has_access == access,
            "missing or unused portable imports or access scope",
        )
    return result


# A lexer for the restricted Rust grammar. Quoted text is always one token.
def rust_tokens(src):
    pos = 0
    tokens = []
    while pos < len(src):
        ch = src[pos]
        if ch.isspace():
            pos += 1
            continue
        if src.startswith("//", pos):
            end = src.find("\n", pos)
            pos = len(src) if end < 0 else end + 1
            continue
        if ch == '"':
            value, pos = json.JSONDecoder().raw_decode(src, pos)
            tokens.append(quoted(value))
            continue
        start = pos
        if ch.isascii() and (ch.isalnum() or ch == "_"):
            while pos < len(src) and src[pos].isascii() and (src[pos].isalnum() or src[pos] == "_"):
                pos += 1
        elif src[pos : pos + 2] in ("::", "->", "..", "&&", "||", "!=", "==", "<=", ">="):
            pos += 2
        else:
            require(ch in ",(){}[];=<>-+*:!?&.", "unsupported Rust token")
            pos += 1
        tokens.append(src[start:pos])
    return tokens


def rust_value(tokens, extended):
    require(tokens, "missing Rust expression")
    if not extended:
        require(
            not set(tokens).intersection({"&", "?", "[", "]", "."})
            and not any(t.isidentifier() and t in RESERVED - {"true", "false"} for t in tokens),
            "unsupported Rust expression",
        )
    cleaned = []
    for t in tokens:
        if t in ("?", "&"):
            continue
        if t.endswith("i64") and t[:-3].isdigit():
            t = t[:-3]
        cleaned.append(
            {"true": "True", "false": "False", "!": "not", "&&": "and", "||": "or"}.get(t, t)
        )
    expr = ast.parse(" ".join(cleaned), mode="eval").body
    for node in ast.walk(expr):
        if not isinstance(node, ast.Call):
            continue
        require(extended, "Rust calls require the portable runtime")
        if not isinstance(node.func, ast.Name):
            continue
        if node.func.id in ("count", "characters", "text"):
            node.func.id = "str" if node.func.id == "text" else "len"

    class Lower(ast.NodeTransformer):
        def visit_Call(self, call):
            self.generic_visit(call)
            if is_call(call, "join") and len(call.args) == 2:
                return ast.BinOp(left=call.args[0], op=ast.Add(), right=call.args[1])
            if (is_call(call, "val") or is_call(call, "title")) and len(call.args) == 1:
                return call.args[0]
            return call

    return ast.unparse(Lower().visit(expr))


def rust_input(src):
    tokens = rust_tokens(src)
    extended = tokens[:1] == ["use"]
    start = rust_tokens(
        "use titus_port::*; fn main() -> Result<(), Box<dyn std::error::Error>> {"
        if extended
        else "fn main() {"
    )
    end = rust_tokens("Ok(()) }" if extended else "}")
    require(
        tokens[: len(start)] == start and tokens[-len(end) :] == end,
        "expected fn main() or a TITUS portable Rust project",
    )
    seq = tokens[len(start) : -len(end)]
    depth = 0
    lines = []
    part = []

    def value(items):
        return rust_value(items, extended)

    for t in seq:
        if t not in ("{", "}", ";"):
            part.append(t)
            continue
        if t == "}":
            require(not part and depth > 0, "unexpected Rust block end")
            depth -= 1
            continue
        require(part, "empty Rust instruction")
        head = part[0]
        if t == "{":
            if head == "if":
                line = "if " + value(part[1:]) + ":"
            elif head == "for" and part[2:3] == ["in"] and ".." in part:
                i = part.index("..")
                name_ok(part[1])
                line = f"for {part[1]} in range({value(part[3:i])}, {value(part[i + 1 :])}):"
            elif part == ["else"]:
                line = "else:"
            else:
                error("unsupported Rust block")
        elif extended and part == rust_tokens("let mut access = Access::default()"):
            part = []
            continue
        elif head == "let" and len(part) > 3:
            name_ok(part[1])
            i = 4 if part[2:4] == [":", "i64"] else 2
            require(part[i : i + 1] == ["="], "expected an immutable Rust binding")
            line = part[1] + " = " + value(part[i + 1 :])
        elif part[:3] == ["println", "!", "("] and part[-1] == ")":
            args = part[3:-1]
            if args[:2] == ['"{}"', ","]:
                val = value(args[2:])
            elif len(args) == 1 and args[0].startswith('"'):
                s = json.loads(args[0])
                if s.startswith("{") and s.endswith("}") and syntax.identifier(s[1:-1]):
                    val = s[1:-1]
                else:
                    require("{" not in s and "}" not in s, "use println! with one {} argument")
                    val = args[0]
            else:
                error("use println! with one {} argument")
            line = "print(" + val + ")"
        elif extended:
            line = value(part)
        else:
            error("unsupported Rust statement")
        lines.append("    " * depth + line)
        depth += int(t == "{")
        part = []
    require(not part and not depth, "unfinished Rust block")
    result = python_input("\n".join(lines), rust=True)
    if not extended:
        require(
            not Writer(True).render(result).startswith("use titus_port::"),
            "Rust input needs the explicit portable API to preserve formatting",
        )
    else:
        # Validate all borrows, propagation operators, runtime calls and wrapper
        # statements against the recovered program, including any edited literals.
        canonical = rust_tokens(Writer(True).render(result))
        require(canonical == tokens, "Rust syntax outside the portable API. No output written")
    return result


def translate(source, language, target):
    require(
        language in EXT and target in EXT and language != target,
        "choose two different supported languages",
    )
    try:
        if language == "python":
            source = python_input(source)
        if language == "rust":
            source = rust_input(source)
        # A TITUS destination must also satisfy the shared profile.
        code = Writer(target == "rust" or target == "titus").render(source)
        return source if target == "titus" else code
    except (SyntaxError, ValueError, RecursionError, OverflowError) as exc:
        raise TitusError(f"portable syntax error: {exc}") from None


def convert(src, target, output=None, project=None):
    src = Path(src)
    origin = next((k for k, v in EXT.items() if src.suffix == v), None)
    require(origin, "expected a .titus, .py or .rs source")
    code = translate(src.read_text(encoding="utf-8"), origin, target)
    if project:
        dest = Path(project).absolute()
        require(not dest.exists() and not dest.is_symlink(), "choose a new project directory")
        assets = Path(__file__).parent
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            base = Path(tmp) / "project"
            base.mkdir()
            main = base / ("main" + EXT[target])
            if target == "python" and "from titus.portable import " in code:
                package = base / "titus"
                package.mkdir()
                (package / "__init__.py").write_text("")
                for name in ("portable", "syntax", "sql", "crypto", "values"):
                    shutil.copyfile(assets / (name + ".py"), package / (name + ".py"))
                (base / "requirements.txt").write_text("cryptography>=50.0.0\n")
            elif target == "rust":
                (base / "src").mkdir()
                main = base / "src/main.rs"
                if code.startswith("use titus_port::"):
                    for f in ("Cargo.lock", "Cargo.toml", "src/lib.rs"):
                        shutil.copyfile(assets / "port" / f, base / f)
                else:
                    (base / "Cargo.toml").write_text(
                        '[package]\nname="portable-example"\nversion="0.1.0"\nedition="2024"\n[profile.release]\noverflow-checks=true\n'
                    )
                # Projects can share CARGO_TARGET_DIR. Give each source a unique output
                # name so Cargo cannot mistake a previously built main for this one.
                ident = hashlib.sha256(code.encode("utf-8")).hexdigest()[:16]
                with (base / "Cargo.toml").open("a", encoding="utf-8") as f:
                    f.write(f'\n[[bin]]\nname="program-{ident}"\npath="src/main.rs"\n')
            if (base / "titus").exists() or (base / "src/lib.rs").exists():
                shutil.copyfile(assets / "port/LICENSE", base / "LICENSE-TITUS")
            main.write_text(code, encoding="utf-8")
            base.rename(dest)
        return str(dest / main.relative_to(base))
    if output:
        out = Path(output)
        require(out.suffix == EXT[target], "wrong output extension")
        with out.open("x", encoding="utf-8") as f:
            f.write(code)
        return str(out)
    return code.rstrip("\n")
