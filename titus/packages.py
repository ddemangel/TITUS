"""Small, offline, single-file packages. Project locks are checked by both engines."""

from pathlib import Path

from .syntax import TitusError, blocks, identifier


def _module(name):
    if not identifier(name) or len(name) > 64:
        raise TitusError("expected an ASCII module name, for example use prices")
    return name + ".titus"


def _library(raw, name):
    if len(raw) > 1024 * 1024:
        raise TitusError(f"{name}: library exceeds 1 MiB")
    try:
        nodes = blocks(raw.decode("utf-8"))
    except (UnicodeError, TitusError) as exc:
        raise TitusError(f"{name}: {exc}") from None
    if not nodes or any(n["t"][0][1] not in ("type", "function") for n in nodes):
        raise TitusError(f"{name}: a library contains only types and functions")
    return nodes


def _lock(base):
    import json

    path = Path(base) / "titus.lock"
    if path.is_symlink() or (Path(base) / "modules").is_symlink():
        raise TitusError("expected a local modules directory and titus.lock")
    if not path.exists():
        return {}
    try:
        entries = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(entries, dict) and all(
            isinstance(v, str) and len(v) == 64 for v in entries.values()
        ):
            return entries
    except (ValueError, RecursionError):
        pass
    raise TitusError("invalid titus.lock")


def add(base, source):
    import hashlib
    import json

    source = Path(source)
    base = Path(base)
    name = source.stem
    if source.name != _module(name):
        raise TitusError("expected module_name.titus")
    entries = _lock(base)
    directory = base / "modules"
    target = directory / source.name
    if name in entries or target.exists() or target.is_symlink():
        raise TitusError(f"{name} already installed or occupied")
    raw = source.read_bytes()
    _library(raw, name)
    entries[name] = hashlib.sha256(raw).hexdigest()
    directory.mkdir(exist_ok=True)
    with target.open("xb") as file:
        file.write(raw)
    from tempfile import NamedTemporaryFile

    temp = None
    try:
        with NamedTemporaryFile(mode="w", dir=base, delete=False, encoding="utf-8") as file:
            temp = Path(file.name)
            json.dump(entries, file, indent=2, sort_keys=True)
            file.write("\n")
        temp.replace(base / "titus.lock")
    except OSError:
        target.unlink(missing_ok=True)
        if temp:
            temp.unlink(missing_ok=True)
        raise
    return entries[name]


def load(base, name):
    import hashlib

    filename = _module(name)
    entry = _lock(base).get(name)
    target = Path(base) / "modules" / filename
    if entry is None:
        raise TitusError(f"unknown module {name}, install with titus pkg add {filename}")
    if target.is_symlink() or not target.is_file():
        raise TitusError(f"missing local module {name}")
    raw = target.read_bytes()
    if hashlib.sha256(raw).hexdigest() != entry:
        raise TitusError(f"{name} has changed since installation")
    return _library(raw, name)


def check(base):
    entries = _lock(base)
    for name in sorted(entries):
        load(base, name)
    return entries


def expand(source, base):
    nodes = blocks(source)
    items = []
    used = set()
    for node in nodes:
        parts = node["t"]
        if parts[0][1] == "use" and len(parts) == 2 and parts[1][0] == "name":
            name = parts[1][1]
            if name in used:
                raise TitusError(f"line {node['n']}: duplicate module {name}")
            used.add(name)
            try:
                items.extend(load(base, name))
            except (TitusError, OSError) as exc:
                raise TitusError(f"line {node['n']}: {exc}") from None
        else:
            items.append(node)
    return items
