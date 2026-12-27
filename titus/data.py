"""Strict, UTF-8 data conversions. Preserve Decimal and reject opaque handles."""

import base64
import csv
import hashlib
import io
import json
import os
import stat
from decimal import Decimal

from .syntax import TitusError

MAX_DATA = 48 * 1024 * 1024


def _text(value):
    if not isinstance(value, str):
        raise TitusError("expected text")
    return value


PACK_MAX = 16 * 1024 * 1024
PACK_MIN = 128


def pack_text(value):
    import zlib

    raw = _text(value).encode("utf-8")
    n = len(raw)
    if n > PACK_MAX:
        raise TitusError("text exceeds 16 MiB")
    if n >= PACK_MIN:
        data = zlib.compress(raw, 1)
        if 14 + 2 * len(data) < n:
            return f"tp1z:{n:08x}:" + data.hex()
    return "tp1r:" + value


def unpack_text(value):
    import zlib

    value = _text(value)
    try:
        if len(value) > PACK_MAX + 5:
            raise ValueError
        if value.startswith("tp1r:") and len(value[5:].encode("utf-8")) <= PACK_MAX:
            return value[5:]
        if not value.startswith("tp1z:") or len(value) < 16 or value[13] != ":" or len(value) % 2:
            raise ValueError
        size = int(value[5:13], 16)
        if not PACK_MIN <= size <= PACK_MAX or size <= len(value) or f"{size:08x}" != value[5:13]:
            raise ValueError
        data = bytes.fromhex(value[14:])
        if data.hex() != value[14:]:
            raise ValueError
        decoder = zlib.decompressobj()
        raw = decoder.decompress(data, size + 1)
        if len(raw) != size or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
            raise ValueError
        return raw.decode("utf-8")
    except (zlib.error, ValueError):
        raise TitusError("invalid text packet") from None


def ensure(condition, message):
    if type(condition) is not bool:
        raise TitusError("ensure expects a boolean and a message")
    _text(message)
    if not condition:
        raise TitusError(message)
    return True


def _object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise TitusError("duplicate JSON field")
    return result


def _reject_constant(_):
    raise TitusError("expected finite JSON numbers")


def json_parse(source):
    try:
        return json.loads(
            _text(source),
            parse_int=Decimal,
            parse_float=Decimal,
            parse_constant=_reject_constant,
            object_pairs_hook=_object,
        )
    except json.JSONDecodeError as exc:
        raise TitusError(f"invalid JSON at {exc.lineno}:{exc.colno} ({exc.msg})") from None


def json_text(value):
    if value is None or type(value) in (str, bool):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, Decimal) and value.is_finite():
        return str(value)
    if isinstance(value, list):
        return "[" + ",".join(map(json_text, value)) + "]"
    if isinstance(value, dict):
        return (
            "{"
            + ",".join(json_text(_text(key)) + ":" + json_text(item) for key, item in value.items())
            + "}"
        )
    raise TitusError("expected JSON data, opaque handles cannot be exported")


def csv_parse(source):
    reader = csv.reader(io.StringIO(_text(source).removeprefix("\ufeff"), newline=""), strict=True)
    try:
        columns = next(reader, [])
        if not columns or not all(columns) or len(set(columns)) != len(columns):
            raise TitusError("CSV needs unique, non-empty headers")
        rows = []
        for row in reader:
            if len(row) != len(columns):
                raise TitusError(f"CSV width mismatch on line {reader.line_num}")
            rows.append(dict(zip(columns, row, strict=True)))
        return rows
    except csv.Error as exc:
        raise TitusError(f"invalid CSV on line {reader.line_num}: {exc}") from None


def csv_text(rows):
    if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict) or not rows[0]:
        raise TitusError("CSV needs a non-empty list of records")
    columns = list(rows[0])
    if not all(isinstance(k, str) and k for k in columns):
        raise TitusError("invalid CSV headers")
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(columns)
    for row in rows:
        if not isinstance(row, dict) or row.keys() != rows[0].keys():
            raise TitusError("inconsistent CSV fields")
        if not all(isinstance(v, (str, bool, Decimal)) for v in row.values()):
            raise TitusError("expected text, booleans or numbers in CSV")
        writer.writerow([row[k] for k in columns])
    return output.getvalue()


def _read(path):
    if not stat.S_ISREG(path.stat().st_mode):
        raise TitusError("expected a regular file")
    with path.open("rb") as file:
        data = file.read(MAX_DATA + 1)
    if len(data) > MAX_DATA:
        raise TitusError("file exceeds 48 MiB")
    return data


def _write(path, raw):
    if len(raw) > MAX_DATA:
        raise TitusError("file exceeds 48 MiB")
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise TitusError("output already exists, choose another name") from None
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(raw)
            file.flush()
            os.fsync(file.fileno())
    except OSError:
        path.unlink(missing_ok=True)
        raise
    return True


def functions(runtime):
    def read(name):
        return _read(runtime.path("read", name))

    def read_text(name):
        return read(name).decode("utf-8")

    def write_text(name, value):
        return _write(runtime.path("write", name), _text(value).encode("utf-8"))

    return {
        "ensure": ensure,
        "pack_text": pack_text,
        "unpack_text": unpack_text,
        "json_parse": json_parse,
        "json_text": json_text,
        "csv_parse": csv_parse,
        "csv_text": csv_text,
        "read_text": read_text,
        "write_text": write_text,
        "read_json": lambda name: json_parse(read_text(name)),
        "read_csv": lambda name: csv_parse(read_text(name)),
        "write_json": lambda name, value: write_text(name, json_text(value)),
        "write_csv": lambda name, rows: write_text(name, csv_text(rows)),
        "sha256": lambda source: hashlib.sha256(_text(source).encode("utf-8")).hexdigest(),
        "file_sha256": lambda name: hashlib.sha256(read(name)).hexdigest(),
        "read_base64": lambda name: base64.b64encode(read(name)).decode("ascii"),
        "write_base64": lambda name, value: _write(
            runtime.path("write", name), base64.b64decode(_text(value), validate=True)
        ),
    }
