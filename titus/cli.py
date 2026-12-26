"""Console entry points shared by source checkouts and installed wheels."""

import argparse
import sys
from pathlib import Path

from . import TitusError, __version__, run
from .compiler import build, compile_source


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0].endswith(".titus"):
        args.insert(0, "run")
    parser = argparse.ArgumentParser(
        prog="titus",
        description="TITUS • Readable programs, bound SQL and post-quantum keys",
    )
    parser.add_argument("--version", action="version", version=f"TITUS {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (
        ("run", "execute a trusted TITUS file"),
        ("check", "type-check the native subset without running it"),
        ("build", "emit C11 and a native executable"),
    ):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("source", type=Path)
        if name == "build":
            command.add_argument("-o", "--output", type=Path)
    opt = parser.parse_args(args)
    src = opt.source.resolve()
    try:
        if opt.command == "build":
            print("Built:", build(src, opt.output))
        else:
            text = src.read_text(encoding="utf-8")
            if opt.command == "check":
                compile_source(text, src.parent)
                print("TITUS native check passed")
            else:
                run(text, src.parent)
    except (OSError, TitusError, UnicodeError, RecursionError) as exc:
        print(f"TITUS • {src.name} • {exc}", file=sys.stderr)
        return 1
    return 0


def compiler_main():
    return main(["build", *sys.argv[1:]])
