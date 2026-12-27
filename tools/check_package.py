"""Install wheel and sdist outside the repository. Check CLIs and native resources."""

import os
import sqlite3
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
        for unit in ["runtime", "sql", "crypto", "keys", "once", "direct", "range"]:
            fname = f"titus/native/{unit}.c"
            if fname not in archive.namelist() or not any(
                name.endswith("/" + fname) for name in source.getnames()
            ):
                raise SystemExit(f"missing C resource: {fname}")
        for name in (
            "titus/studio.html",
            "titus/convert.py",
            "titus/verification.py",
            "titus/portable.py",
            "titus/port/LICENSE",
            "titus/port/Cargo.toml",
            "titus/port/Cargo.lock",
            "titus/port/src/lib.rs",
            "titus/apps/shop/counter.titus",
            "titus/apps/shop/server.titus",
            "titus/apps/shop/setup.titus",
            "titus/apps/shop/client.titus",
            "titus/apps/orders/main.titus",
            "titus/apps/stream/main.titus",
            "titus/apps/stock/before.titus",
            "titus/apps/budget/main.titus",
            "titus/apps/schema/setup.titus",
            "titus/apps/schema/before.titus",
            "titus/apps/schema/main.titus",
            "titus/schema.py",
            "titus/bytecode.py",
            "titus/hosted.py",
            "titus/cross.py",
            "titus/apps/meter/main.titus",
            "titus/apps/meter/rules.json",
            "titus/apps/meter/events.csv",
            "titus/c11.py",
            "titus/core/emit.titus",
            "titus/core/parse.titus",
            "titus/frontend.py",
            "titus/native/transport.c",
            "titus/native/pack.c",
            "titus/native/rustcrypto.c",
            "titus/native/core_driver.c",
            "titus/direct.py",
            "titus/targets.py",
            "titus/apps/vault/sample.bin",
            "titus/apps/api/client.titus",
        ):
            if name not in archive.namelist() or not any(
                n.endswith("/" + name) for n in source.getnames()
            ):
                raise SystemExit(f"missing demo asset: {name}")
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
            if "Verified = 24" not in execute(bin_dir / "titus", "demo", "stream"):
                raise SystemExit("stream demonstration failed")
            if "1 order • 1300 cents" not in execute(bin_dir / "titus", "demo", "shop"):
                raise SystemExit("shop demo failed")
            portable = ROOT / "examples/quickstart/04_orders_with_signature.titus"
            check = execute(
                bin_dir / "titus",
                "verify",
                portable,
                "--expect",
                portable.with_suffix(".txt"),
                "--engines",
                "python",
                "bytecode",
                "roundtrip",
            )
            if "PASS 4 executions and expected file agree" not in check:
                raise SystemExit("installed verification failed")
            execute(
                bin_dir / "titus", "convert", portable, "--to", "python", "--project", "py-shop"
            )
            execute(
                bin_dir / "titus",
                "convert",
                "py-shop/main.py",
                "--to",
                "rust",
                "--project",
                "rs-shop",
            )
            execute(
                bin_dir / "titus",
                "convert",
                "rs-shop/src/main.rs",
                "--to",
                "titus",
                "-o",
                "back.titus",
            )
            if execute(bin_dir / "python", "py-shop/main.py") != execute(
                bin_dir / "titus", "back.titus"
            ):
                raise SystemExit("portable shop mismatch")
            demo = execute(bin_dir / "titus", "demo", "all")
            if "3 mesures vérifiées" not in demo or "ready" not in demo or "2 carnets" not in demo:
                raise SystemExit("installed demos failed")
            if "Coût des tâches = 70" not in demo or "État final = Livré" not in demo:
                raise SystemExit("incident demos failed")
            if sqlite3.sqlite_version_info >= (3, 37, 0) and (
                "schema mismatch" not in demo or "Livraison = Nice" not in demo
            ):
                raise SystemExit("schema demonstration failed")
            execute(bin_dir / "titus", "new", "meter", "meter")
            execute(bin_dir / "titusc", "meter/main.titus", "--backend", "bytecode")
            for _ in range(2):
                run = execute(bin_dir / "python", "-I", "meter/main.pyz")
                if "Energy = 1.35 kWh" not in run or "Readings = 2" not in run:
                    raise SystemExit("installed bytecode compiler failed")
            execute(bin_dir / "titus", "new", "budget", "quota")
            if "--native" in sys.argv:
                parity = execute(bin_dir / "titus", "demo", "compiler")
                if "interpreter = C11 = direct" not in parity:
                    raise SystemExit("direct compiler demo failed")
                execute(bin_dir / "titusc", "quota/main.titus", "--backend", "direct")
                execute(bin_dir / "titusc", "quota/main.titus")
                if execute(folder / "quota/main.direct") != execute(folder / "quota/main"):
                    raise SystemExit("direct once results differ from C11")
                if execute(folder / "quota/main") != execute(bin_dir / "titus", "quota/main.titus"):
                    raise SystemExit("once results differ")
            page = Path(execute(bin_dir / "titus", "play", "--path"))
            if page.read_bytes() != (ROOT / "titus/studio.html").read_bytes():
                raise SystemExit("installed studio differs")
            execute(bin_dir / "titus", "new", "orders", "sample")
            if execute(bin_dir / "titus", "sample/main.titus") != execute(
                bin_dir / "titus", "demo"
            ):
                raise SystemExit("copied demo mismatch")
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
            print(
                f"PASS {package.name} • {version} • clean installation, CLI, supported demos, studio and copied project"
            )


if __name__ == "__main__":
    main()
