"""Install wheel and sdist outside the repository. Check CLIs and native resources."""

import os
import subprocess
import sys
import tarfile
import tempfile
import venv
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def main():
    (wheel,) = sorted((ROOT / "dist").glob("*.whl"))
    (sdist,) = sorted((ROOT / "dist").glob("*.tar.gz"))
    with ZipFile(wheel) as archive, tarfile.open(sdist) as source:
        for unit in ["runtime", "sql", "crypto", "keys"]:
            fname = f"titus/native/{unit}.c"
            if fname not in archive.namelist() or not any(
                name.endswith("/" + fname) for name in source.getnames()
            ):
                raise SystemExit(f"missing C resource: {fname}")
        for path in archive.namelist() + source.getnames():
            if path.endswith((".key", ".pem", ".db", ".pyc")) or "node_modules" in path:
                raise SystemExit(f"private or generated file: {path}")
    for package in [wheel, sdist]:
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            env = {**os.environ, "PYTHONNOUSERSITE": "1"}
            env.pop("PYTHONPATH", None)
            venv.EnvBuilder(with_pip=True).create(folder / "venv")
            bin_dir = folder / "venv" / "bin"

            def execute(*args, folder=folder, env=env):
                return subprocess.run(
                    args,
                    cwd=folder,
                    env=env,
                    check=True,
                    stdout=subprocess.PIPE,
                    text=True,
                    timeout=240,
                ).stdout.strip()

            execute(
                bin_dir / "python", "-m", "pip", "install", "--disable-pip-version-check", package
            )
            execute(bin_dir / "python", "-m", "pip", "check")
            version = execute(bin_dir / "titus", "--version")
            if version.split()[-1] not in package.name:
                raise SystemExit("wrong installed version")
            for name in ("shop", "sign", "encrypt", "orders"):
                f = folder / f"{name}.titus"
                f.write_bytes((ROOT / "examples" / f.name).read_bytes())
                output = execute(bin_dir / "titus", f)
                check = execute(bin_dir / "python", "-m", "titus", "check", f)
                if "passed" not in check or not output:
                    raise SystemExit("empty CLI output")
                if name == "shop" or "--native" in sys.argv:
                    execute(bin_dir / "titusc", f)
                    if execute(f.with_suffix("")) != output:
                        raise SystemExit("native output differs from interpreter")
            print(f"PASS {package.name} • {version} • clean installation and CLI")


if __name__ == "__main__":
    main()
