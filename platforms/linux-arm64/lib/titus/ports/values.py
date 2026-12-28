"""Opaque values shared by the interpreter and the crypto providers."""


class Secret:
    __slots__ = ("_value",)

    def __init__(self, value):
        self._value = value

    def __repr__(self):
        return "<secret>"
