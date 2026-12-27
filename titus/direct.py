"""Generate native assembly from the same checked operations as the C11 emitter."""

import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from .compiler import NATIVE, compact_flags, flags, is_obj, lower, native_libraries
from .syntax import TitusError
from .targets import Address, host_target, machine


class Emitter:
    def __init__(self, cpu, symbol, fn):
        self.cpu = cpu
        self.blocks = []
        self.overflow = cpu.unique()
        self.checked = False
        # The runtime drops every reference in the leading region on exit.
        refs = [name for name, typ in fn.slots() if is_obj(typ)]
        plain = [name for name, typ in fn.slots() if not is_obj(typ)]
        arity = max(
            (len(op[5]) - 1 for op in fn.ops if op[0] == "put" and op[4] == "call"), default=0
        )
        scratch = ["@statement", "@row", "@hash", "@status"] + [f"@arg{i}" for i in range(arity)]
        slots = refs + plain + scratch
        self.base, self.objects = Address(slots[0]), len(refs)
        cpu.start(symbol, slots)
        cpu.enter(len(slots))
        for index, name in enumerate(fn.params):
            cpu.incoming(index)
            cpu.save("v_" + name, "share" if is_obj(fn.vars[name]) else None)
        for index, op in enumerate(fn.ops):
            next_else = index + 1 < len(fn.ops) and fn.ops[index + 1][0] == "else"
            self.operation(op, next_else)
        if self.blocks:
            raise AssertionError("unbalanced native control flow")
        if fn.top:
            self.leave(0, False)
        if self.checked:
            cpu.label(self.overflow)
            cpu.call("overflow")

    def leave(self, value, owned):
        self.cpu.call("leave", self.base, self.objects, value, int(owned))
        self.cpu.epilogue()

    def arithmetic(self, op, x, y):
        self.checked = True
        self.cpu.binary(op, x, y, self.overflow)

    def literal(self, value):
        raw = value.encode("utf-8")
        self.cpu.call("literal", raw, len(raw))

    def expression(self, typ, op, args):
        m = self.cpu
        match op, args:
            case "integer" | "copy", (value,):
                m.load(value, m.result)
            case "literal", (text,):
                self.literal(text)
            case "masked", ():
                self.literal("<secret>")
            case "not", (value,):
                m.load(value, m.result)
                m.invert()
            case "different", (x, y):
                m.call("same", x, y)
                m.invert()
            case "field" | "index", (record, index):
                m.call("get_obj" if is_obj(typ) else "get_int", record, index)
            case "compare", (cmp, x, y):
                m.binary(cmp, x, y, self.overflow)
            case "add" | "sub" | "mul", (x, y):
                self.arithmetic(op, x, y)
            case "call", (fn, *params):
                m.invoke_function(fn, params)
            case "db_open", (path,):
                m.call("db_open", path.encode())
            case "pq_generate", (alg,):
                m.call("pq_generate", int(alg == "KEM_ALG"))
            case "pq_load", (path, alg):
                m.call("pq_load", path.encode(), int(alg == "KEM_ALG"))
            case "pq_save", (path, key):
                m.call("pq_save", path.encode(), key)
            case "receipt", ():
                done = m.unique()
                for index, text in enumerate(("replay", "applied")):
                    skip = m.unique()
                    m.binary("==", "@status", index, self.overflow)
                    m.branch(skip)
                    self.literal(text)
                    m.jump(done)
                    m.label(skip)
                self.literal("rejected")
                m.label(done)
            case (
                (
                    "new_list"
                    | "new_record"
                    | "pack_text"
                    | "unpack_text"
                    | "to_text"
                    | "bool_text"
                    | "list_text"
                    | "length"
                    | "concat"
                    | "sum_ints"
                    | "sum_range"
                    | "same"
                    | "pq_sign"
                    | "pq_verify"
                    | "pq_encrypt"
                    | "pq_decrypt"
                ),
                _,
            ):
                m.call(op, *args)
            case _:
                raise AssertionError(f"unhandled native expression {op}")

    def begin_loop(self, i, start, end, each=False):
        m = self.cpu
        test, done = m.unique(), m.unique()
        m.assign(i, start)
        m.label(test)
        if each:
            m.call("length", end)
            m.store("@status")
            end = "@status"
        m.binary("<", i, end, self.overflow)
        m.branch(done)
        self.blocks.append((done, i, test))

    def end_block(self, next_else):
        m = self.cpu
        done, i, test = self.blocks.pop()
        if i:
            self.arithmetic("add", i, 1)
            m.store(i)
            m.jump(test)
        elif next_else:
            after = m.unique()
            m.jump(after)
            self.blocks.append((after, None, None))
        m.label(done)

    def operation(self, op, next_else):
        m = self.cpu
        match op:
            case ("put", dst, typ, owned, kind, args):
                self.expression(typ, kind, args)
                m.save(dst, ("own" if owned else "share") if is_obj(typ) else None)
            case ("assign", dst, typ, item, index):
                if index is None:
                    m.load(item, m.result)
                else:
                    m.call("get_obj" if is_obj(typ) else "get_int", item, index)
                m.save(dst, "share" if is_obj(typ) else None)
            case ("move", dst, src):
                m.assign(dst, src)
            case ("if", cond, inverse):
                done = m.unique()
                m.load(cond, m.result)
                m.branch(done, inverse)
                self.blocks.append((done, None, None))
            case ("else",):
                # The preceding end emitted the branch over this block.
                pass
            case ("end",):
                self.end_block(next_else)
            case ("range", i, start, end):
                self.begin_loop(i, start, end)
            case ("each", i, lst):
                self.begin_loop(i, 0, lst, True)
            case ("return", item, typ):
                self.leave(item, is_obj(typ))
            case ("query", out, db, query, row, params):
                self.statement(db, query, params, row, out)
            case ("once", *args):
                self.once(*args)
            case ("end_receipt", n):
                m.call("line", n)
            case (
                (
                    "line"
                    | "ensure"
                    | "space"
                    | "newline"
                    | "write_text"
                    | "print_text"
                    | "add_obj"
                    | "add_int"
                    | "set_obj"
                    | "set_int"
                    | "push_obj"
                    | "push_int"
                ) as fn,
                *args,
            ):
                m.call(fn, *args)
            case _:
                raise AssertionError(f"unhandled native instruction {op[0]}")

    def statement(self, db, query, params, row=None, out=None):
        m = self.cpu
        st = "@statement"
        m.call("sql_prepare", db, query.encode())
        m.store(st)
        if row:
            m.call("check_count", st, len(row.fields))
            for i, (name, _) in enumerate(row.fields):
                m.call("check_column", st, i, name.encode())
        for n, (value, typ) in enumerate(params, 1):
            m.call("bind_" + typ, st, n, value)
        loop, done = m.unique(), m.unique()
        m.label(loop)
        m.call("sql_step", db, st)
        m.branch(done)
        if row:
            m.call("new_record")
            m.store("@row")
            for i, (_, typ) in enumerate(row.fields):
                m.call("col_" + typ, "@row", st, i)
            m.call("row", out, "@row")
        m.jump(loop)
        m.label(done)
        m.call("sql_finish", st)

    def once(self, n, handle, scope, request, plan, capture):
        m = self.cpu
        fp = "@hash"
        m.call("once_hash_new")
        m.store(fp)
        for _, sql, values in plan:
            raw = sql.encode()
            m.call("once_query", fp, raw, len(raw))
            for value, typ in values:
                m.call("once_" + typ, fp, value)
        done = m.unique()
        m.assign("@status", 0)
        m.call("once_begin", handle, scope, request, fp)
        m.branch(done)
        m.assign("@status", 2)
        for line, sql, values in plan:
            m.call("line", line)
            self.statement(handle, sql, values)
            m.call("once_check", handle, int(capture))
            m.branch(done)
        m.call("line", n)
        m.call("once_commit")
        m.assign("@status", 1)
        m.label(done)


def assembly(source, base=".", target=None, *, compact=False):
    """Return assembly and the fixed runtime features needed for the final link."""
    program = lower(source, base, compact=compact)
    cpu = machine(target or host_target())
    for name, fn in program.functions:
        Emitter(cpu, "titus_" + name, fn)
    Emitter(cpu, "titus_entry", program.main)
    return cpu.finish(), program.features


def _tool(args, step):
    result = subprocess.run(args, capture_output=True, text=True, timeout=180)
    if result.returncode:
        raise TitusError(
            f"{step} failed. Check CC and the selected libraries.\n{result.stderr[-1800:]}"
        )


def _runtime_object(folder, cc, options):
    """Reuse only the fixed direct runtime. Re-preprocess all C headers on every build."""
    import hashlib
    import json
    import shutil
    import stat
    import sys
    from tempfile import NamedTemporaryFile

    cache = Path.home() / ".cache" / "titus-direct-v1"
    cache.mkdir(parents=True, mode=0o700, exist_ok=True)
    entry = cache.lstat()
    if not stat.S_ISDIR(entry.st_mode) or entry.st_uid != os.getuid() or entry.st_mode & 0o077:
        raise TitusError("incremental builds require a private ~/.cache/titus-direct-v1 directory")

    source = folder / "runtime.i"
    obj = folder / "runtime.o"
    _tool(
        [*cc, *options, "-E", str(NATIVE / "direct.c"), "-o", str(source)], "runtime preprocessing"
    )
    driver = Path(shutil.which(cc[0]) or cc[0]).resolve(strict=True)
    version = subprocess.run([*cc, "--version"], capture_output=True, timeout=30)
    if version.returncode:
        raise TitusError("cannot identify CC for incremental build")
    digest = hashlib.sha256(
        json.dumps([host_target(), str(driver), cc, options], ensure_ascii=True).encode()
    )
    with driver.open("rb") as f:
        digest.update(hashlib.file_digest(f, "sha256").digest())
    digest.update(hashlib.sha256(version.stdout).digest())
    digest.update(source.read_bytes())
    cached = cache / digest.hexdigest()
    if not cached.is_symlink() and cached.is_file() and cached.stat().st_size <= 64 * 1024 * 1024:
        raw = cached.read_bytes()
        checksum, content = raw[:32], raw[32:]
        if content and hashlib.sha256(content).digest() == checksum:
            obj.write_bytes(content)
            print("Reused direct runtime", file=sys.stderr)
            return obj
    _tool([*cc, *options, "-c", str(source), "-o", str(obj)], "runtime compilation")
    content = obj.read_bytes()
    if len(content) + 32 <= 64 * 1024 * 1024:
        with NamedTemporaryFile(dir=cache, delete=False) as f:
            tmp = Path(f.name)
            try:
                f.write(hashlib.sha256(content).digest())
                f.write(content)
                f.close()
                tmp.replace(cached)
            finally:
                tmp.unlink(missing_ok=True)
    print("Compiled direct runtime", file=sys.stderr)
    return obj


def build_direct(
    path,
    output=None,
    *,
    emit_asm=False,
    target=None,
    provider="openssl",
    compact=False,
    incremental=False,
):
    """Assemble TITUS code, then link it with the unmodified runtime via a fixed ABI."""
    src = Path(path).absolute()
    if src.suffix != ".titus":
        raise TitusError("expected a .titus source file")
    if incremental and (emit_asm or target or os.name != "posix"):
        raise TitusError("incremental builds require a local POSIX direct executable")
    if target and not emit_asm:
        raise TitusError("cross-target output requires --emit-asm")
    dst = Path(output).absolute() if output else src.with_suffix(".s" if emit_asm else ".direct")
    if dst.exists() or dst.is_symlink() or dst.resolve() == src.resolve():
        raise TitusError("output exists, choose a new destination with -o")
    code, features = assembly(src.read_text(encoding="utf-8"), src.parent, target, compact=compact)
    with TemporaryDirectory(dir=dst.parent) as tmp:
        folder = Path(tmp)
        asm = folder / "program.s"
        asm.write_text(code, encoding="utf-8")
        artifact = asm
        if not emit_asm:
            cc = flags("CC", "cc")
            if not cc:
                raise TitusError("CC must name an assembler and linker driver")
            obj = folder / "program.o"
            artifact = folder / "program"
            _tool([*cc, "-c", str(asm), "-o", str(obj)], "TITUS assembly")
            definitions = [f"-DTITUS_USES_{feature.upper()}=1" for feature in sorted(features)]
            libs = native_libraries(features, provider)
            if provider == "rustcrypto":
                definitions.append("-DTITUS_RUSTCRYPTO=1")
            options = [
                "-std=c11",
                *flags("CPPFLAGS"),
                *flags("CFLAGS", "-O2"),
                *compact_flags(compact),
                *definitions,
            ]
            runtime = NATIVE / "direct.c"
            if incremental:
                runtime = _runtime_object(
                    folder, cc, [opt for opt in options if not opt.startswith("-Wl,")]
                )
            _tool(
                [
                    *cc,
                    *options,
                    str(runtime),
                    str(obj),
                    "-o",
                    str(artifact),
                    *flags("LDFLAGS"),
                    *libs,
                ],
                "TITUS runtime build and link",
            )
        # Hard-linking a complete, local file fails atomically if the destination appeared.
        os.link(artifact, dst)
    return str(dst)
