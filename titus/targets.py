"""Instruction selection for 64-bit Linux and Darwin. Only generated names enter assembly."""

import platform
import sys
from dataclasses import dataclass

from .syntax import TitusError

TARGETS = ("linux-x86_64", "linux-arm64", "macos-x86_64", "macos-arm64")


def host_target():
    cpu = platform.machine().lower()
    cpu = {"aarch64": "arm64", "amd64": "x86_64"}.get(cpu, cpu)
    system = "macos" if sys.platform == "darwin" else sys.platform
    return f"{system}-{cpu}"


def machine(target):
    if target not in TARGETS:
        raise TitusError(f"unsupported direct target {target}, try the C11 backend")
    cls = Arm64 if target.endswith("arm64") else X86
    return cls(target.startswith("macos"))


@dataclass(frozen=True)
class Address:
    slot: str


class Machine:
    def __init__(self, mac):
        self.mac = mac
        self.prefix = "_" if mac else ""
        self.lines = [".text"]
        self.literals = {}
        self.slots = {}
        self.counter = 0

    def unique(self):
        self.counter += 1
        return ("Ltt" if self.mac else ".Ltt") + str(self.counter)

    def label(self, name):
        self.lines.append(name + ":")

    def emit(self, *lines):
        self.lines.extend("    " + line for line in lines)

    def literal(self, data):
        if data not in self.literals:
            self.literals[data] = self.unique()
        return self.literals[data]

    def start(self, name, slots):
        self.slots = {slot: 8 * n for n, slot in enumerate(slots)}
        symbol = self.prefix + name
        self.lines.append(".p2align 4")
        if name == "titus_entry":
            self.lines.append(".globl " + symbol)
        if not self.mac:
            self.lines.append(f".type {symbol}, @function")
        self.label(symbol)
        self.prologue()

    def finish(self):
        if self.literals:
            self.lines.append(".section __TEXT,__const" if self.mac else ".section .rodata")
        for data, label in self.literals.items():
            self.label(label)
            raw = data + b"\0"
            for i in range(0, len(raw), 24):
                self.emit(".byte " + ", ".join(map(str, raw[i : i + 24])))
        if not self.mac:
            self.lines.append('.section .note.GNU-stack,"",@progbits')
        return "\n".join(self.lines) + "\n"

    def call(self, name, *args):
        for i, arg in enumerate(args):
            self.load(arg, self.args[i])
        self.invoke(self.prefix + "tt_" + name)

    def invoke_function(self, symbol, values):
        for i, arg in enumerate(values):
            self.load(arg, self.result)
            self.store(f"@arg{i}")
        self.load(Address("@arg0") if values else 0, self.args[0])
        self.invoke(self.prefix + "titus_" + symbol)

    def save(self, dest, mode=None):
        if mode:
            self.move(self.result, self.args[1])
            self.load(Address(dest), self.args[0])
            self.invoke(self.prefix + "tt_" + mode)
        else:
            self.store(dest)

    def assign(self, dst, value):
        self.load(value, self.result)
        self.store(dst)


class X86(Machine):
    # System V AMD64. r12 holds the current frame and r13 the incoming argument vector.
    args = ("%rdi", "%rsi", "%rdx", "%rcx")
    result = "%rax"

    def prologue(self):
        self.emit("pushq %rbp", "movq %rsp, %rbp", "pushq %r12", "pushq %r13", "movq %rdi, %r13")

    def epilogue(self):
        self.emit("popq %r13", "popq %r12", "popq %rbp", "ret")

    def enter(self, count):
        self.call("enter", count)
        self.emit("movq %rax, %r12")

    def incoming(self, n):
        self.emit(f"movq {8 * n}(%r13), %rax")

    def move(self, src, dst):
        self.emit(f"movq {src}, {dst}")

    def load(self, value, reg):
        if isinstance(value, Address):
            self.emit(f"leaq {self.slots[value.slot]}(%r12), {reg}")
        elif isinstance(value, bytes):
            self.emit(f"leaq {self.literal(value)}(%rip), {reg}")
        elif isinstance(value, int):
            self.emit(f"movabsq ${value}, {reg}")
        else:
            self.emit(f"movq {self.slots[value]}(%r12), {reg}")

    def store(self, dst):
        self.emit(f"movq %rax, {self.slots[dst]}(%r12)")

    def invoke(self, symbol):
        self.emit("call " + symbol)

    def jump(self, label):
        self.emit("jmp " + label)

    def branch(self, label, yes=False):
        self.emit("testq %rax, %rax", ("jnz " if yes else "jz ") + label)

    def invert(self):
        self.emit("xorq $1, %rax")

    def binary(self, op, x, y, overflow):
        self.load(x, self.result)
        self.load(y, "%r10")
        if op in ("add", "sub", "mul"):
            ins = {"add": "addq", "sub": "subq", "mul": "imulq"}[op]
            self.emit(f"{ins} %r10, %rax", "jo " + overflow)
        else:
            cond = {"==": "e", "!=": "ne", "<": "l", "<=": "le", ">": "g", ">=": "ge"}[op]
            self.emit("cmpq %r10, %rax", f"set{cond} %al", "movzbq %al, %rax")


class Arm64(Machine):
    # AAPCS64 and Darwin. Avoid the reserved x18 and keep SP 16-byte aligned.
    args = ("x0", "x1", "x2", "x3")
    result = "x0"

    def prologue(self):
        self.emit(
            "stp x29, x30, [sp, #-32]!", "mov x29, sp", "stp x19, x20, [sp, #16]", "mov x20, x0"
        )

    def epilogue(self):
        self.emit("ldp x19, x20, [sp, #16]", "ldp x29, x30, [sp], #32", "ret")

    def enter(self, count):
        self.call("enter", count)
        self.emit("mov x19, x0")

    def incoming(self, n):
        self.emit(f"ldr x0, {self.memory('x20', 8 * n)}")

    def move(self, src, dst):
        self.emit(f"mov {dst}, {src}")

    def number(self, reg, n):
        self.emit(f"movz {reg}, #{n & 65535}")
        for shift in (16, 32, 48):
            if word := (n >> shift) & 65535:
                self.emit(f"movk {reg}, #{word}, lsl #{shift}")

    def memory(self, base, offset):
        if offset < 32768:
            return f"[{base}, #{offset}]"
        self.number("x16", offset)
        return f"[{base}, x16]"

    def load(self, value, reg):
        if isinstance(value, Address):
            offset = self.slots[value.slot]
            if offset < 4096:
                self.emit(f"add {reg}, x19, #{offset}")
            else:
                self.number("x16", offset)
                self.emit(f"add {reg}, x19, x16")
        elif isinstance(value, bytes):
            label = self.literal(value)
            page, lo = (
                (label + "@PAGE", label + "@PAGEOFF") if self.mac else (label, ":lo12:" + label)
            )
            self.emit(f"adrp {reg}, {page}", f"add {reg}, {reg}, {lo}")
        elif isinstance(value, int):
            self.number(reg, value)
        else:
            self.emit(f"ldr {reg}, {self.memory('x19', self.slots[value])}")

    def store(self, dst):
        self.emit(f"str x0, {self.memory('x19', self.slots[dst])}")

    def invoke(self, symbol):
        self.emit("bl " + symbol)

    def jump(self, label):
        self.emit("b " + label)

    def branch(self, label, yes=False):
        self.emit(("cbnz " if yes else "cbz ") + "x0, " + label)

    def invert(self):
        self.emit("eor x0, x0, #1")

    def binary(self, op, x, y, overflow):
        self.load(x, "x0")
        self.load(y, "x9")
        if op == "mul":
            self.emit(
                "smulh x10, x0, x9", "mul x0, x0, x9", "cmp x10, x0, asr #63", "b.ne " + overflow
            )
        elif op in ("add", "sub"):
            self.emit(f"{op}s x0, x0, x9", "b.vs " + overflow)
        else:
            cond = {"==": "eq", "!=": "ne", "<": "lt", "<=": "le", ">": "gt", ">=": "ge"}[op]
            self.emit("cmp x0, x9", f"cset x0, {cond}")
