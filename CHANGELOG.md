# Changelog

## 0.2.0 · 2026-12-26

- Adopted TITUS, `.titus` sources, `titus` and `titusc` commands and installable Python distributions.
- Shared the expression grammar, SQL binder and structural diagnostics between engines. Added explicit quote and brace escaping.
- Extended ML-DSA-65 to native executables. Added ML-KEM-768 with HKDF-SHA-256 and AES-256-GCM, plus encrypted PKCS#8 persistence on both backends.
- Preserved integer precision in SQLite, added result schema checks, closed connections deterministically and moved bundled SQL examples into memory.
- Added native masked output, integer totals, safer list type inference, runtime allocation accounting and explicit build destinations.
- Added the bilingual offline demo, browser export checks, package checks and opt-in release workflows.

### Migrating prototype programs

Rename source extensions to `.titus`. Use literal `allow` paths at top level. Indent consistently with spaces. Use doubled quotes and braces for literal characters. Replace raw SQL parameters with unquoted `{name}` bindings and use the supported statement families in the manual. Run the tests on disposable databases before using persistent data. Compile from source again for this release. The Python package requires Python 3.11 or newer.

## 0.1 · Prototype

Interpreter, typed C backend, records, lists, SQLite and interpreter-only signatures.
