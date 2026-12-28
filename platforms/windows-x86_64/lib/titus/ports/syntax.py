"""Shared TITUS lexer, indentation rules, expressions and interpolation."""


class TitusError(Exception):
    """A user-facing source or runtime diagnostic."""


KEY_FUNCTIONS = {
    "signing_keys",
    "sign",
    "verify",
    "encryption_keys",
    "encrypt",
    "decrypt",
    "save_key",
    "load_signing_keys",
    "load_encryption_keys",
}

WORDS = {
    "and",
    "or",
    "not",
    "true",
    "false",
    "if",
    "else",
    "for",
    "each",
    "in",
    "function",
    "return",
    "print",
    "type",
    "try",
    "catch",
    "allow",
    "sql",
}
BUILTINS = KEY_FUNCTIONS | {
    "range",
    "len",
    "text",
    "append",
    "database",
    "secret",
    "sum",
    "read_lines",
    "number",
}
PERMISSIONS = ("database", "read", "key", "write", "network", "listen")
DATA_FUNCTIONS = {
    "pack_text",
    "unpack_text",
    "ensure",
    "json_parse",
    "json_text",
    "csv_parse",
    "csv_text",
    "read_csv",
    "read_json",
    "read_text",
    "write_text",
    "write_json",
    "write_csv",
    "read_base64",
    "write_base64",
    "file_sha256",
    "sha256",
}
NET_FUNCTIONS = {
    "get_json_stream",
    "wait_any",
    "cancel",
    "get_json",
    "post_json",
    "serve_json",
    "get_json_async",
    "get_json_many",
    "wait",
}
LEVELS = (("or",), ("and",), ("==", "!=", "<", ">", "<=", ">="), ("+", "-"), ("*", "/"))


def identifier(value):
    return value.isascii() and value.isidentifier()


def tokens(line, n):
    result = []
    pos = 0
    while pos < len(line):
        start = pos
        ch = line[pos]
        pos += 1
        if ch.isspace():
            continue
        if ch == "#":
            break
        if ch == '"':
            while pos < len(line):
                if line[pos] == '"':
                    pos += 1
                    if pos == len(line) or line[pos] != '"':
                        break
                pos += 1
            else:
                raise TitusError(f"line {n}: unterminated text")
            result.append(("str", '"' + line[start + 1 : pos - 1].replace('""', '"') + '"'))
            continue
        if ch.isascii() and (ch.isalpha() or ch == "_"):
            kind = "name"
            while (
                pos < len(line)
                and line[pos].isascii()
                and (line[pos].isalnum() or line[pos] == "_")
            ):
                pos += 1
        elif ch in "0123456789":
            kind = "num"
            while pos < len(line) and line[pos] in "0123456789":
                pos += 1
            if line[pos : pos + 1] == "." and line[pos + 1 : pos + 2].isdigit():
                pos += 1
                while pos < len(line) and line[pos] in "0123456789":
                    pos += 1
        elif line[start : pos + 1] in ("==", "!=", "<=", ">="):
            kind = "op"
            pos += 1
        elif ch in "-+*/<>()[],.=:":
            kind = "op"
        else:
            raise TitusError(f"line {n}, column {start + 1}: unexpected {ch!r}")
        result.append((kind, line[start:pos]))
    return result


def blocks(source):
    if "\0" in source:
        raise TitusError("NUL is not allowed in source")
    root = []
    stack = [(0, root)]
    sql = None
    for n, raw in enumerate(source.splitlines(), 1):
        content = raw.strip()
        if not content or content.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if raw[indent].isspace():
            raise TitusError(f"line {n}: indent with spaces")
        if sql:
            if indent > sql[0]:
                sql[1]["sql"].append(content)
                continue
            sql = None
        if indent > stack[-1][0]:
            parent = stack[-1][1]
            statement = parent[-1]["t"] if parent else []
            captures_once = statement[1:3] == [("op", "="), ("name", "once")]
            if (
                not statement
                or not captures_once
                and statement[0][1]
                not in (
                    "type",
                    "function",
                    "if",
                    "else",
                    "for",
                    "try",
                    "catch",
                    "once",
                )
            ):
                raise TitusError(f"line {n}: unexpected indentation")
            if len(stack) >= 100:
                raise TitusError(f"line {n}: blocks nested too deeply")
            stack.append((indent, parent[-1]["body"]))
        while indent < stack[-1][0]:
            stack.pop()
        if indent != stack[-1][0]:
            raise TitusError(f"line {n}: indentation does not match an outer block")
        parts = tokens(content, n)
        node = {"n": n, "t": parts, "body": [], "sql": []}
        stack[-1][1].append(node)
        if parts[-1] == ("name", "sql"):
            sql = (indent, node)
    validate(root)
    return root


def validate(nodes, top=True, in_function=False):
    previous = None
    for index, node in enumerate(nodes):
        parts = node["t"]
        words = [v for _, v in parts]
        head = words[0]

        def bad(msg, node=node):
            raise TitusError(f"line {node['n']}: {msg}")

        if head in ("allow", "function", "type") and not top:
            bad(f"'{head}' must be at the top level")
        if head == "use" and len(parts) == 2 and parts[1][0] == "name" and not top:
            bad("use must be at the top level")
        captured = words[1:3] == ["=", "once"]
        if (head == "once" or captured) and node["body"]:
            from .sql import prepare

            try:
                expr = parse(parts[2:] if captured else parts)
            except TitusError as exc:
                bad(str(exc))
            if expr[:2] != ("call", "once") or len(expr[2]) != 3 or expr[2][0][0] != "var":
                bad('use once(db, "scope", request_id) with an indented SQL block')
            db, scope, request = expr[2]
            if any(item[0] not in ("str", "var", "field") for item in (scope, request)):
                bad("once expects a scope and a request ID as text")
            for item in (scope, request):
                while item[0] == "field":
                    item = item[1]
                if item[0] not in ("var", "str"):
                    bad("once expects plain names, fields or text")
            if db[1] in WORDS:
                bad("once expects a database variable")
            for stmt in node["body"]:
                if stmt["t"] != [("name", db[1]), ("name", "sql")] or stmt["body"]:
                    bad("once only accepts SQL writes on the selected database")
                try:
                    query = prepare("\n".join(stmt["sql"]))
                except TitusError as exc:
                    bad(str(exc))
                if query.verb not in ("insert", "update", "delete"):
                    bad("once expects INSERT, UPDATE or DELETE")
                stmt["prepared"] = query
            if captured and head == db[1]:
                bad("store the result in a separate variable")
            node["once"] = (db, scope, request)
            node["receipt"] = head if captured else None
        if head == "allow":
            if len(parts) != 3 or words[1] not in PERMISSIONS or parts[2][0] != "str":
                bad('use: allow database|read|write|key|network|listen "resource"')
            if not words[2][1:-1] or "{" in words[2] or "}" in words[2]:
                bad("use a literal, non-empty permission path")
        if head in ("if", "else", "function", "for", "type", "try", "catch") and not node["body"]:
            bad(f"'{head}' needs an indented block")
        if head == "else" and (previous != "if" or len(parts) != 1):
            bad("'else' must follow 'if'")
        if head == "try" and (
            len(parts) != 1 or index + 1 >= len(nodes) or nodes[index + 1]["t"][0][1] != "catch"
        ):
            bad("'try' needs 'catch'")
        if head == "catch" and (previous != "try" or len(parts) != 2 or parts[1][0] != "name"):
            bad("use: catch error after try")
        if head == "return" and not in_function:
            bad("'return' outside a function")
        if head == "for" and (
            len(parts) < 5 or words[1] != "each" or words[3] != "in" or parts[2][0] != "name"
        ):
            bad("use: for each x in list")
        if head == "function":
            names = [v for k, v in parts[1:] if k == "name"]
            if not names or words != ["function", names[0], "("] + " , ".join(names[1:]).split() + [
                ")"
            ]:
                bad("use: function name(a, b)")
            if (
                names[0] in WORDS | BUILTINS
                or len(set(names[1:])) != len(names) - 1
                or WORDS.intersection(names[1:])
            ):
                bad("duplicate or reserved name")
        if head == "type":
            if (
                len(parts) != 2
                or parts[1][0] != "name"
                or words[1] in WORDS | BUILTINS | {"list", "bool"}
            ):
                bad("use: type Name with a unique name")
            fields = set()
            for field in node["body"]:
                t = field["t"]
                if (
                    len(t) not in (3, 5)
                    or t[0][0] != "name"
                    or t[1][1] != ":"
                    or (len(t) == 5 and [x[1] for x in t[2:4]] != ["list", "of"])
                    or t[0][1] in fields
                    or field["body"]
                ):
                    raise TitusError(f"line {field['n']}: expected a unique field: type")
                fields.add(t[0][1])
            if len(fields) > 64:
                bad("a type needs 1 to 64 fields")
        elif node["body"]:
            validate(node["body"], False, in_function or head == "function")
        if parts[-1][1] == "sql" and not node["sql"]:
            bad("expected indented SQL")
        if (
            len(parts) > 1
            and words[1] == "="
            and (parts[0][0] != "name" or head in WORDS | BUILTINS)
        ):
            bad("expected a variable name, not a reserved word")
        previous = head


def parse(parts):
    """Parse once per expression. Only the native backend restricts numeric width."""
    pos = 0

    def peek():
        return parts[pos][1] if pos < len(parts) else None

    def take(want=None):
        nonlocal pos
        if pos == len(parts) or (want and want != peek()):
            raise TitusError(f"expected {want or 'a value'}")
        pos += 1
        return parts[pos - 1]

    def level(n=0):
        if n == len(LEVELS):
            return unary()
        left = level(n + 1)
        while peek() in LEVELS[n]:
            op = take()[1]
            left = ("op", op, left, level(n + 1))
        return left

    def sequence(end):
        args = []
        while peek() != end:
            args.append(level())
            if peek() != end:
                take(",")
        take(end)
        return args

    def unary():
        if peek() in ("not", "-"):
            return ("un", take()[1], unary())
        kind, val = take()
        if kind == "num":
            tree = ("num", val)
        elif kind == "str":
            tree = ("str", val[1:-1])
        elif val == "[":
            tree = ("list", sequence("]"))
        elif val in ("true", "false"):
            tree = ("bool", val == "true")
        elif val == "(":
            tree = level()
            take(")")
        elif kind == "name" and val not in WORDS:
            tree = ("var", val)
        else:
            raise TitusError(f"unexpected '{val}'")
        while peek() in (".", "[", "("):
            op = take()[1]
            if op == ".":
                kind, field = take()
                if kind != "name":
                    raise TitusError("expected a field name")
                tree = ("field", tree, field)
            elif op == "[":
                tree = ("index", tree, level())
                take("]")
            else:
                args = sequence(")")
                tree = ("call", tree[1], args) if tree[0] == "var" else ("apply", tree, args)
        return tree

    tree = level()
    if pos != len(parts):
        raise TitusError(f"unexpected '{peek()}'")
    return tree


def path_tree(path):
    names = path.split(".")
    if not all(map(identifier, names)):
        raise TitusError("expected a name or record field inside braces")
    node = ("var", names[0])
    for name in names[1:]:
        node = ("field", node, name)
    return node


def interpolate(text):
    """Yield (literal, value) pairs. Doubled braces are literal braces."""
    pos = 0
    literal = []
    while pos < len(text):
        if text[pos : pos + 2] in ("{{", "}}"):
            literal.append(text[pos])
            pos += 2
        elif text[pos] == "{" and (end := text.find("}", pos + 1)) >= 0:
            name = text[pos + 1 : end]
            if all(map(identifier, name.split("."))):
                yield "".join(literal), path_tree(name)
                literal = []
                pos = end + 1
            else:
                literal.append("{")
                pos += 1
        else:
            literal.append(text[pos])
            pos += 1
    yield "".join(literal), None
