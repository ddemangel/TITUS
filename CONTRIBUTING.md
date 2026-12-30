# Contributing to TITUS

Work on a branch with trusted fixtures and disposable inputs. Use Debian 13 x86-64 with the [native prerequisites](selfhost/README.md) for a full rebuild.

- Change the parser in `titus/core/parse.titus` and compiler passes in `selfhost/src/`. Follow the concatenation order in `selfhost/Makefile`. Regenerate the assembled compiler, C seed and affected images together. Inspect the generated changes.
- Keep the C runtime and bundled third-party notices in sync with distributed kits. Provide a small regression test and compare interpreter and compiled output.
- Run `make test`, `make isolated`, `make parity` and `make sanitize`. Follow the [packed build instructions](README.md#build-and-test-on-linux) for the optional LLVM path.
- Compare `node selfhost/tests/applications.cjs bin/titus --llvm --full`, `node selfhost/tests/lines.cjs bin/titus --llvm` and `node selfhost/tests/shop.cjs bin/titus --llvm` on Linux x86-64. Use `make docs-test` to run both README editions.
- Check the editor with `TEST_TITUS="$PWD/bin/titus" node editors/vscode/test.cjs`. Build the browser examples with Node.js 24 and `npm ci --prefix playground --ignore-scripts && npm run build --prefix playground`.
- Keep generated binaries and platform archives in the release assets. The release workflow checks all five native kits and rebuilds the exact source archive before publishing.

Report sensitive issues via [SECURITY.md](SECURITY.md). Never commit credentials, private keys or real databases.
