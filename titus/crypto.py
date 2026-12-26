"""ML-DSA-65, ML-KEM-768 and encrypted PKCS#8 via PyCA cryptography.

Public values are lowercase hexadecimal on both backends. Private keys remain
opaque. See docs/CRYPTO.md for the versioned message framing and key policy.
"""

import os
import stat
from functools import wraps
from pathlib import Path

from cryptography.exceptions import InvalidSignature, InvalidTag, UnsupportedAlgorithm
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import mldsa, mlkem
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from .syntax import TitusError

LABEL = b"TITUS/1:ML-KEM-768+HKDF-SHA256+AES-256-GCM"
PREFIX = "titus1."
MAX_MESSAGE = 16 * 1024 * 1024
KEM_BYTES = 1088
NONCE_BYTES = 12
TAG_BYTES = 16
SIG_BYTES = 3309
DSA = mldsa.MLDSA65PrivateKey
KEM = mlkem.MLKEM768PrivateKey


class Secret:
    __slots__ = ("_value",)

    def __init__(self, value):
        self._value = value

    def __repr__(self):
        return "<secret>"


def supported(fn):
    @wraps(fn)
    def checked(*args):
        try:
            return fn(*args)
        except UnsupportedAlgorithm:
            raise TitusError(
                "post-quantum provider unavailable; install a current cryptography wheel"
            ) from None

    return checked


def _bytes(text):
    if not isinstance(text, str):
        raise TitusError("expected text")
    raw = text.encode("utf-8")
    if len(raw) > MAX_MESSAGE:
        raise TitusError("message exceeds 16 MiB")
    return raw


def _raw(value, size):
    if not isinstance(value, str) or len(value) != size * 2:
        raise ValueError
    data = bytes.fromhex(value)
    if value != data.hex():
        raise ValueError
    return data


def _private(key, cls):
    if not isinstance(key, Secret) or not isinstance(key._value, cls):
        raise TitusError("expected a matching private key")
    return key._value


def _pair(key):
    return {"private": Secret(key), "public": key.public_key().public_bytes_raw().hex()}


@supported
def signing_keys():
    return _pair(DSA.generate())


@supported
def encryption_keys():
    return _pair(KEM.generate())


@supported
def sign(message, private):
    return _private(private, DSA).sign(_bytes(message)).hex()


@supported
def verify(message, signature, public):
    raw = _bytes(message)
    if not isinstance(signature, str) or not isinstance(public, str):
        raise TitusError("use: verify(text, signature, keys.public)")
    try:
        key = mldsa.MLDSA65PublicKey.from_public_bytes(_raw(public, 1952))
        key.verify(_raw(signature, SIG_BYTES), raw)
        return True
    except (InvalidSignature, ValueError):
        return False


def _cipher(secret):
    material = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=LABEL).derive(secret)
    return AESGCM(material)


@supported
def encrypt(message, public):
    raw = _bytes(message)
    try:
        key = mlkem.MLKEM768PublicKey.from_public_bytes(_raw(public, 1184))
        secret, enc = key.encapsulate()
    except ValueError:
        raise TitusError("invalid ML-KEM-768 public key") from None
    nonce = os.urandom(NONCE_BYTES)
    payload = _cipher(secret).encrypt(nonce, raw, LABEL + enc)
    return PREFIX + (enc + nonce + payload).hex()


@supported
def decrypt(message, private):
    key = _private(private, KEM)
    try:
        if not isinstance(message, str) or not message.startswith(PREFIX):
            raise ValueError
        size = (len(message) - len(PREFIX)) // 2
        if not 0 <= size - KEM_BYTES - NONCE_BYTES - TAG_BYTES <= MAX_MESSAGE:
            raise ValueError
        data = _raw(message[len(PREFIX) :], size)
        enc = data[:KEM_BYTES]
        nonce = data[KEM_BYTES : KEM_BYTES + NONCE_BYTES]
        payload = data[KEM_BYTES + NONCE_BYTES :]
        secret = key.decapsulate(enc)
        return _cipher(secret).decrypt(nonce, payload, LABEL + enc).decode("utf-8")
    except (InvalidTag, ValueError):
        raise TitusError("decryption failed") from None


def key_path(base, name):
    if (
        not isinstance(name, str)
        or not name.endswith(".pem")
        or name.startswith(".")
        or not name.isascii()
        or not all(c.isalnum() or c in "_-." for c in name)
    ):
        raise TitusError("use a local key filename such as alice.pem")
    return Path(base).resolve() / name


def _password():
    value = os.environ.get("TITUS_KEY_PASSWORD", "")
    if len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise TitusError("set TITUS_KEY_PASSWORD to 32 random bytes in lowercase hex")
    if os.name != "posix" or not hasattr(os, "O_NOFOLLOW"):
        raise TitusError("key files require POSIX permissions and O_NOFOLLOW")
    return value.encode("ascii")


@supported
def save_key(path, private):
    key = _private(private, (DSA, KEM))
    data = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.BestAvailableEncryption(_password()),
    )
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    except FileExistsError:
        raise TitusError("key file already exists") from None
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    except OSError:
        path.unlink(missing_ok=True)
        raise
    return True


@supported
def load_key(path, cls):
    password = _password()
    try:
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
            info = os.fstat(stream.fileno())
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_mode & 0o077
                or info.st_uid != os.geteuid()
                or info.st_nlink != 1
                or info.st_size > 65536
            ):
                raise ValueError
            data = stream.read(65537)
        if not data.startswith(b"-----BEGIN ENCRYPTED PRIVATE KEY-----") or len(data) > 65536:
            raise ValueError
        key = serialization.load_pem_private_key(data, password)
        if not isinstance(key, cls):
            raise TypeError
        return _pair(key)
    except (ValueError, TypeError, OSError, UnsupportedAlgorithm):
        raise TitusError("cannot load encrypted key") from None
