**How many orders should three clicks create?** Download `TITUS-Boutique.html` below. Open it locally, order two notebooks, then retry twice. You should see one order, €13.00 and eight notebooks remaining. Download `studio.html` to edit and run your own TITUS examples locally.

## What changed

- `titus verify` compares the interpreter, bytecode, C11, direct assembly, generated Python, compiled Rust and TITUS recovered from Rust. Add `--expect` to check against a known receipt.
- Portable `ensure` checks follow your business rule through source conversions. The signed order example checks both available and insufficient stock.
- The interpreter reuses SQL syntax in loops and binds each new value. `titus check` skips C generation. `--backend direct --incremental` can reuse the fixed runtime object between builds.
- VS Code users can run four portable checks from the Command Palette.

## Try it

Extract the source archive, open a terminal in its root on macOS or Linux with Python 3.11+ and run the following commands. The first install downloads dependencies.

```bash
python3 install.py
source .venv/bin/activate
titus --version
titus verify examples/quickstart/04_orders_with_signature.titus --expect examples/quickstart/04_orders_with_signature.txt --engines bytecode python roundtrip
```

The expected line is `PASS 4 executions and expected file agree`. Remove the `--engines` selection for all seven paths on a supported host with GCC or Clang, SQLite, OpenSSL 3.5+ and Cargo.

**Experimental release.** Use trusted programs and synthetic data. Conversion covers a shared subset. The compiler is partially self-hosted. Its native expression parser and C11 emitter are written in TITUS. Type checking, conversion and interpretation still use Python. An independent security audit remains open.

[README](https://github.com/ddemangel/TITUS/blob/v0.7.0/README.md) · [Guide en français](https://github.com/ddemangel/TITUS/blob/v0.7.0/docs/GUIDE_FR.md) · [Validation](https://github.com/ddemangel/TITUS/blob/v0.7.0/docs/VALIDATION.md) · [Security model](https://github.com/ddemangel/TITUS/blob/v0.7.0/SECURITY.md)
