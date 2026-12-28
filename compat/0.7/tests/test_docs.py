"""Run every TITUS code fence from the two manuals and README as a separate program."""

import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from titus import run
from titus.compiler import compile_source

ROOT = Path(__file__).resolve().parents[1]


class Manuals(unittest.TestCase):
    def test_examples(self):
        count = 0
        for file in ("MANUAL.md", "README.md", "docs/GUIDE_FR.md"):
            for index, block in enumerate(
                (ROOT / file).read_text(encoding="utf-8").split("```titus\n")[1:]
            ):
                source = block.split("```")[0]
                with (
                    self.subTest(file=file, example=index + 1),
                    tempfile.TemporaryDirectory() as work,
                ):
                    out = StringIO()
                    with redirect_stdout(out):
                        run(source, work)
                    self.assertTrue(out.getvalue())
                    if not source.startswith("try\n"):
                        compile_source(source, work)
                    count += 1
        self.assertGreaterEqual(count, 12)
