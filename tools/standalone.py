"""Build the optional self-contained CLI for this host. Run from a clean checkout."""

import os
import subprocess
import sys
from pathlib import Path


def frozen_main():
    from titus.cli import main

    args = sys.argv[1:]
    # Demos run isolated instances using the source checkout's module convention.
    if args[:2] == ["-m", "titus"]:
        args = args[2:]
    if Path(sys.executable).stem == "titusc":
        args = ["build", *args] if args != ["--version"] else args
    return main(args)


def package():
    import argparse
    from importlib.metadata import distribution
    from shutil import copyfile
    from tempfile import TemporaryDirectory

    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=root / "build/standalone")
    out = parser.parse_args().out.absolute()
    out.mkdir(parents=True, exist_ok=True)
    dest = out / "titus"
    if dest.exists() or dest.is_symlink():
        raise SystemExit("use a new destination")
    with TemporaryDirectory() as work:
        args = [
            sys.executable,
            "-m",
            "PyInstaller",
            "--onedir",
            "--noupx",
            "--name",
            "titus",
            "--noconfirm",
            "--paths",
            str(root),
            "--distpath",
            str(out),
            "--workpath",
            work,
            "--specpath",
            work,
        ]
        for pattern in (
            "native/*.c",
            "port/LICENSE",
            "port/Cargo.toml",
            "port/Cargo.lock",
            "port/src/*.rs",
            "core/*.titus",
            "apps/*/*.titus",
            "apps/*/*.csv",
            "apps/*/*.json",
            "apps/*/*.txt",
            "apps/*/sample.bin",
            "studio.html",
            "*.py",
        ):
            for f in sorted((root / "titus").glob(pattern)):
                args += ["--add-data", str(f) + os.pathsep + str(f.parent.relative_to(root))]
        subprocess.run([*args, str(Path(__file__).resolve())], cwd=root, check=True)
    notices = dest / "licenses"
    notices.mkdir()
    copyfile(root / "LICENSE", notices / "TITUS.txt")
    copyfile(Path(os.__file__).parent / "LICENSE.txt", notices / "Python.txt")
    for name in ("cryptography", "cffi", "pycparser", "pyinstaller", "setuptools"):
        dist = distribution(name)
        for f in dist.files or []:
            if f.name.startswith(("LICENSE", "COPYING", "NOTICE")):
                path = Path(f.locate())
                if path.is_file():
                    copyfile(path, notices / f"{name}-{f.name}")
    if sys.platform == "linux":
        for package in ("libgcc-s1", "libncursesw6"):
            text = Path("/usr/share/doc") / package / "copyright"
            if text.is_file():
                copyfile(text, notices / (package + ".txt"))
    for name in ("README.md", "MANUAL.md", "SECURITY.md", "TITUS-Boutique.html", "TITUS-Demo.html"):
        if not (root / name).is_file() and name.endswith(".html"):
            continue
        copyfile(root / name, dest / name)
    from shutil import copytree

    copytree(root / "docs", dest / "docs")
    (dest / "examples").mkdir()
    copytree(root / "examples/quickstart", dest / "examples/quickstart")
    copyfile(root / "examples/README.md", dest / "examples/README.md")
    for f in (root / "examples").glob("*.titus"):
        copyfile(f, dest / "examples" / f.name)
    executable = dest / ("titus.exe" if os.name == "nt" else "titus")
    alias = executable.with_name("titusc" + executable.suffix)
    os.link(executable, alias)
    subprocess.run([executable, "--version"], check=True, cwd=out)
    print(dest)


if __name__ == "__main__":
    if getattr(sys, "frozen", False):
        raise SystemExit(frozen_main())
    package()
