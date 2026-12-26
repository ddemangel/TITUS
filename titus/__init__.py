"""TITUS programming language."""

from ._version import __version__
from .interpreter import run
from .syntax import TitusError

__all__ = ["TitusError", "run", "__version__"]
