"""Console entry points shared by source checkouts and installed wheels."""

import argparse
import subprocess
import sys
from pathlib import Path

from . import TitusError, __version__, run
from .demos import STEPS


def diagnostic(message, source):
    line = message.partition("line ")[2].split(":", 1)[0].split(",", 1)[0]
    lines = source.splitlines()
    if line.isdecimal() and len(line) < 10 and 1 <= int(line) <= len(lines):
        content = lines[int(line) - 1]
        if '"' not in content and "'" not in content:
            return f"{message}\n  {line} │ {content[:180]}"
    return message


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0].endswith(".titus"):
        args.insert(0, "run")
    parser = argparse.ArgumentParser(
        prog="titus", description="TITUS • Readable programs, bound SQL and post-quantum keys"
    )
    parser.add_argument("--version", action="version", version=f"TITUS {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (
        ("run", "execute a trusted TITUS file"),
        ("verify", "compare outputs of a trusted portable TITUS program"),
        ("check", "type-check the native subset without running it"),
        ("build", "compile to C11, direct assembly or CPython bytecode"),
    ):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("source", type=Path)
        if name == "verify":
            from .verification import ENGINES

            command.add_argument(
                "--engines",
                nargs="+",
                choices=ENGINES,
                default=ENGINES,
                help="compare these engines with TITUS (default: all)",
            )
            command.add_argument(
                "--expect", type=Path, help="also require the output in this UTF-8 file"
            )
        if name == "check":
            command.add_argument(
                "--against",
                type=Path,
                metavar="SNAPSHOT.db",
                help="compare declared column layouts with a closed SQLite backup (read only)",
            )
        if name == "build":
            from .cross import CROSS_TARGETS
            from .targets import TARGETS

            command.add_argument("-o", "--output", type=Path)
            command.add_argument(
                "--incremental",
                action="store_true",
                help="reuse the compiled runtime for local direct builds",
            )
            command.add_argument(
                "--compact",
                action="store_true",
                help="pack large literals when profitable and trim unused native sections",
            )
            command.add_argument(
                "--provider",
                choices=("openssl", "rustcrypto"),
                default="openssl",
                help="native crypto library for an executable. RustCrypto is experimental",
            )
            command.add_argument(
                "--backend",
                choices=("c11", "direct", "bytecode"),
                help="c11 (default), direct (assembly) or bytecode (.pyz)",
            )
            command.add_argument(
                "--emit-asm",
                "-S",
                action="store_true",
                help="emit direct assembly only, without invoking build tools",
            )
            command.add_argument(
                "--target",
                choices=(*TARGETS, *CROSS_TARGETS),
                help="assembly target with -S, or wasm32-wasi / windows-x86_64 via Zig",
            )
    translate = commands.add_parser(
        "convert", help="translate a portable .titus, .py or .rs source"
    )
    translate.add_argument("source", type=Path)
    translate.add_argument("--to", choices=("python", "rust", "titus"), required=True)
    dest = translate.add_mutually_exclusive_group()
    dest.add_argument("-o", "--output", type=Path, help="new output file, otherwise print the code")
    dest.add_argument("--project", type=Path, help="new project including required support sources")
    examples = commands.add_parser("demo", help="run a disposable demonstration")
    examples.add_argument(
        "app",
        choices=[*STEPS, "shop", "cases", "all", "compiler", "stream"],
        default="orders",
        nargs="?",
    )
    examples.add_argument("--source", action="store_true", help="print runnable TITUS source")
    new = commands.add_parser("new", help="copy an application into a fresh directory")
    new.add_argument("app", choices=[*STEPS, "shop"])
    new.add_argument("directory", type=Path)
    play = commands.add_parser("play", help="open the offline TITUS editor")
    play.add_argument("--path", action="store_true", help="print the page location")
    package = commands.add_parser("pkg", help="manage local function and type libraries")
    actions = package.add_subparsers(dest="operation", required=True)
    actions.add_parser("add").add_argument("library", type=Path)
    actions.add_parser("check")
    actions.add_parser("list")
    opt = parser.parse_args(args)
    label, text = opt.command, ""
    try:
        if opt.command == "verify":
            from .verification import verify

            label = opt.source.name
            verify(opt.source, opt.engines, opt.expect)
        elif opt.command == "convert":
            from .convert import convert

            print(convert(opt.source, opt.to, opt.output, opt.project))
        elif opt.command == "run" and str(opt.source) == "-":
            label = "stdin"
            text = sys.stdin.read()
            run(text, Path.cwd())
        elif opt.command in ("demo", "new"):
            from .demos import create, demo

            if opt.command == "new":
                create(opt.app, opt.directory)
                print(opt.directory.resolve())
            else:
                demo(opt.app, opt.source)
        elif opt.command == "play":
            import webbrowser

            page = Path(__file__).resolve().with_name("studio.html")
            if not page.is_file():
                raise TitusError("build the offline editor with npm run build --prefix playground")
            print(page)
            if not opt.path:
                webbrowser.open(page.as_uri())
        elif opt.command == "pkg":
            from . import packages

            if opt.operation == "add":
                print(opt.library.stem, packages.add(Path.cwd(), opt.library))
            else:
                entries = packages.check(Path.cwd())
                for name, digest in sorted(entries.items()):
                    print(name, digest)
                print(f"{len(entries)} module(s) verified")
        else:
            src = opt.source.resolve()
            label = src.name
            text = src.read_text(encoding="utf-8")
            if opt.command == "run":
                run(text, src.parent)
            else:
                from .compiler import build, lower

                if opt.command == "check":
                    lower(text, src.parent)
                    if opt.against is not None:
                        from .schema import check_against

                        count = check_against(text, src.parent, opt.against)
                        print(f"SQLite column layout matched: {count} table(s)")
                    print("TITUS native check passed")
                else:
                    if opt.incremental and (opt.backend != "direct" or opt.emit_asm or opt.target):
                        raise TitusError(
                            "--incremental requires --backend direct for local executables"
                        )
                    if opt.compact and (opt.backend == "bytecode" or opt.target or opt.emit_asm):
                        raise TitusError("compact requires a local native executable")
                    if opt.provider != "openssl" and (
                        opt.backend == "bytecode" or opt.target or opt.emit_asm
                    ):
                        raise TitusError("select a provider only for local native executables")
                    if opt.backend == "bytecode":
                        from .bytecode import build_bytecode

                        if opt.emit_asm or opt.target:
                            raise TitusError(
                                "bytecode builds cannot select an assembly or cross target"
                            )
                        print("Built:", build_bytecode(src, opt.output))
                        return 0
                    if opt.target in CROSS_TARGETS:
                        from .cross import cross_build

                        if opt.emit_asm or opt.backend == "direct":
                            raise TitusError("cross targets use the C11 backend")
                        print("Built:", cross_build(src, opt.output, opt.target))
                        return 0
                    if opt.target and not opt.emit_asm:
                        raise TitusError("--target requires --emit-asm")
                    if opt.backend == "c11" and opt.emit_asm:
                        raise TitusError("--emit-asm requires the direct backend")
                    if opt.backend == "direct" or opt.emit_asm:
                        from .direct import build_direct

                        print(
                            "Built:",
                            build_direct(
                                src,
                                opt.output,
                                emit_asm=opt.emit_asm,
                                target=opt.target,
                                provider=opt.provider,
                                compact=opt.compact,
                                incremental=opt.incremental,
                            ),
                        )
                    else:
                        print(
                            "Built:",
                            build(src, opt.output, provider=opt.provider, compact=opt.compact),
                        )
    except (OSError, TitusError, UnicodeError, RecursionError, subprocess.TimeoutExpired) as exc:
        print(f"TITUS • {label} • {diagnostic(str(exc), text)}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


def compiler_main():
    return main(["--version"] if sys.argv[1:] == ["--version"] else ["build", *sys.argv[1:]])
