"""Ephemeral opaque handles backed by Noble inside the TITUS worker."""

from js import titusPQ
from pyodide.ffi import JsException

from .syntax import TitusError
from .values import Secret


def _text(value):
    if not isinstance(value, str):
        raise TitusError("expected text")
    return value


def _private(key, kind):
    if not isinstance(key, Secret) or type(key._value) is not tuple or key._value[0] != kind:
        raise TitusError("expected a matching private key")
    return key._value[1]


def _keys(kind):
    handle = titusPQ.generate(kind)
    return {"private": Secret((kind, handle)), "public": titusPQ.publicKey(handle)}


def signing_keys():
    return _keys("dsa")


def encryption_keys():
    return _keys("kem")


def sign(message, key):
    return titusPQ.sign(_text(message), _private(key, "dsa"))


def verify(message, proof, public):
    return titusPQ.verify(_text(message), _text(proof), _text(public))


def encrypt(message, public):
    try:
        return titusPQ.encrypt(_text(message), _text(public))
    except JsException:
        raise TitusError("encryption failed") from None


def decrypt(box, key):
    try:
        return titusPQ.decrypt(_text(box), _private(key, "kem"))
    except JsException:
        raise TitusError("decryption failed") from None


def key_path(*_):
    raise TitusError("key files require the CLI")


DSA = KEM = None
save_key = load_key = key_path
