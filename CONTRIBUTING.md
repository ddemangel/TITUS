# Contributing to TITUS

Work on a branch with trusted fixtures and disposable inputs. Use Debian 13 x86-64 with the [native prerequisites](selfhost/README.md) for a full rebuild.

- Change the parser in `titus/core/parse.titus` and compiler passes in `selfhost/src/`. Follow the concatenation order in `selfhost/Makefile`. Regenerate the assembled compiler, C seed and affected images together. Inspect the generated changes.
- Keep the C runtime and bundled third-party notices in sync with distributed kits. Provide a small regression test and compare interpreter and compiled output.
- Run `make distribution`, `make parity`, `make isolated`, `make test` and `make sanitize`. Check the example corpus and regenerate hashes with `sh selfhost/tests/manifest.sh > SHA256SUMS` after intended changes. Verify them with `sha256sum --quiet -c SHA256SUMS`.
- Run `node selfhost/tests/docs.cjs` and `TEST_TITUS="$PWD/platforms/linux-x86_64/bin/titus" node editors/vscode/test.cjs` for the public examples and VS Code host simulation. See [measurements](benchmarks/) for performance changes.
- The [0.7 tree](https://github.com/ddemangel/TITUS/blob/v0.7.0/CONTRIBUTING.md) has its own tests and dependencies. Keep it independent. Its web sources are used to rebuild the historical site.

Report sensitive issues via [SECURITY.md](SECURITY.md). Never commit credentials, private keys or real databases.
