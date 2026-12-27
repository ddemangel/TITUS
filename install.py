"""Install the local project into a local environment and run the first demo."""

import os
import subprocess
import sys
import venv
from pathlib import Path


def main():
    if sys.version_info < (3, 11):  # noqa: UP036 - bootstrap may run before Python selection
        raise SystemExit("TITUS requires Python 3.11 or newer")
    root = Path(__file__).resolve().parent
    target = root / ".venv"
    if target.is_symlink() or (target.exists() and not (target / "pyvenv.cfg").is_file()):
        raise SystemExit("Expected a local virtual environment at .venv")
    if not target.exists():
        venv.EnvBuilder(with_pip=True).create(target)
    binary = target / ("Scripts" if os.name == "nt" else "bin")
    python = binary / ("python.exe" if os.name == "nt" else "python")
    cli = binary / ("titus.exe" if os.name == "nt" else "titus")
    dist = root / "dist/titus_lang-0.6.0a1-py3-none-any.whl"
    env = {**os.environ, "PYTHONNOUSERSITE": "1", "PYTHONUTF8": "1"}
    env.pop("PYTHONPATH", None)

    def call(*args):
        subprocess.run(args, cwd=target, check=True, env=env)

    call(
        python,
        "-m",
        "pip",
        "install",
        "--disable-pip-version-check",
        dist if dist.is_file() else root,
    )
    call(python, "-m", "pip", "check")
    call(cli, "--version")
    call(cli, "demo")
    print("Cas pratiques •", cli, "demo cases")
    print("Next •", cli, "demo all")
    print("Studio •", cli, "play")


if __name__ == "__main__":
    main()
