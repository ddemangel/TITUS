# Contributing to TITUS

Work on a branch with trusted fixtures and disposable inputs. Use Debian 13 x86-64 with the [native prerequisites](selfhost/README.md) for a full rebuild.

- Change the parser in `titus/core/parse.titus` and compiler passes in `selfhost/src/`. Follow the concatenation order in `selfhost/Makefile`. Regenerate the assembled compiler, C seed and affected images together. Inspect the generated changes.
- Keep the C runtime and bundled third-party notices in sync with distributed kits. Provide a small regression test and compare interpreter and compiled output.
- Run `make test`, `make isolated`, `make parity` and `make sanitize`. Follow the [packed build instructions](README.md#build-and-test-on-linux) for the optional LLVM path.
- Compare `node selfhost/tests/applications.cjs bin/titus --llvm --full`, `node selfhost/tests/lines.cjs bin/titus --llvm` and `node selfhost/tests/shop.cjs bin/titus --llvm` on Linux x86-64. Use `make docs-test` to run both README editions.
- Check the editor with `TEST_TITUS="$PWD/bin/titus" node editors/vscode/test.cjs`. Build the browser examples with Node.js 24 and `npm ci --prefix playground --ignore-scripts && npm run build --prefix playground`.
- Keep generated binaries and platform archives in the release assets. The release workflow checks all five native kits and rebuilds the exact source archive before publishing.

Report sensitive issues via [SECURITY.md](SECURITY.md). Never commit credentials, private keys or real databases.

## Required checks

The protected branch keeps its existing check names. The four portable checks use the same frozen reference corpus and current documentation. Their numbers identify historical CI contexts. The actual engines are listed below.

| Required check | Test on the 0.15 release |
|---|---|
| portable (3.11) | Interpreter |
| portable (3.12) | Direct build |
| portable (3.13) | C11 build |
| portable (3.14) | LLVM build |
| native | Cold bootstrap without LLVM, rollback, checked arithmetic and signed orders |
| package | Require successful assembly, source rebuild, package installations and both compiled CodeQL scans, then compare all five kits with the source archive, including benchmarks |
| action | Run the repository action on the shop source using the tested Linux kit |
| playground / browser | Build and test the offline demo and shop in a browser |

The [comparison workflow](.github/workflows/compare.yml) is separate. Its timing samples document particular runs. Use [the benchmark guide](bench/README.md) to reproduce them. The compiler and distribution never require Python or Rust.

## Publishing package metadata

The release job computes the checksums from the final archives, then generates and tests `titus.rb`, `titus.json` and `PKGBUILD`. After the release has been verified, copy its exact `titus.rb` to `Formula/titus.rb` and `titus.json` to `bucket/titus.json` in a follow-up pull request. The public installation tests use the published URLs with empty caches. Keep the tap and bucket on the previous release until the new archives are downloadable.
