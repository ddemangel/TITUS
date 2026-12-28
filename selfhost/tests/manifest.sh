#!/bin/sh
# Native toolchain and fixtures only. Ignore build directories and editor files.
set -eu
git ls-files -z -- Makefile examples selfhost titus/apps titus/core titus/native \
    platforms playground/studio/data.titus editors/vscode benchmarks |
    LC_ALL=C sort -z | xargs -0 sha256sum
