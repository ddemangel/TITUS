<p align="center"><img src="assets/titus.webp" width="154" alt="TITUS"></p>

# TITUS

**TITUS IS THE ULTIMATE SIMPLICITY** · *Write less. Build safer.*

**Language · [TITUS (`.titus`)](#what-is-written-in-titus)** · [Compiler source](selfhost/src/) · [Applications](titus/apps/) · [VS Code](editors/vscode/)

[**TITUS 0.10.0 · Native release**](docs/RELEASE_0.10.0.md) · [Download for Linux, macOS or Windows](https://github.com/ddemangel/TITUS/releases/latest) · [Guide en français](docs/GUIDE_FR.md) · [Benchmarks](benchmarks/) · [Platform tests](docs/VALIDATION.md) · [Migrating from 0.7](MANUAL.md) · [CI](https://github.com/ddemangel/TITUS/actions/workflows/main.yml)

**A customer clicks “Buy” three times. How many orders do you ship?** TITUS combines parameterized SQLite, explicit permissions and signed messages in one language. The shop records a single sale, returns the same receipt on retries and rejects changes to a signed order.

## Try it on Linux

From a checkout or an unpacked Linux x86-64 download with glibc 2.38 or newer, run these commands. The native tools need **no Python or Rust installation**.

```sh
export PATH="$PWD/platforms/linux-x86_64/bin:$PATH"
titus --version
titus demo shop
```

Check that the first command prints `TITUS 0.10.0`. Look for **applied → replay → replay**. The client then receives HTTP 403 for a modified message and 409 for conflicting use of the same order ID. **8 notebooks remain** out of 10. The [client](titus/apps/shop/client.titus), [server](titus/apps/shop/server.titus) and SQLite database run locally with disposable data and keys.

[Other platforms](platforms/NOTICE.md) · [Five copyable recipes](examples/README.md) · [Offline 0.7 shop](https://github.com/ddemangel/TITUS/releases/download/v0.7.0/TITUS-Boutique.html)

[Build from source](selfhost/README.md) with the C bootstrap in [TITUS-0.10.0-source.tar.gz](https://github.com/ddemangel/TITUS/releases/download/v0.10.0/TITUS-0.10.0-source.tar.gz). This archive needs no precompiled TITUS executable. A regular checkout uses the bundled compiler to regenerate the same C file.

## What changed in 0.10

- **TITUS compiles itself.** The type checker, compiler, interpreter and converter are written in TITUS. Build directly for Linux x86-64 or ARM64 with the supplied runtime images. A C toolchain is needed to rebuild the runtime from source. [Rebuild and compare](selfhost/README.md).
- **Process independent messages in batches.** Sign, verify, encrypt and decrypt ordered lists on Linux. Keep SQLite writes on the owning thread. [Working batch](benchmarks/batched.titus).
- **Check a program before running it.** Editors and coding assistants can read the [language profile](selfhost/spec.json), send code on stdin and receive a diagnostic with a code, line and suggested fix. [VS Code extension](editors/vscode/README.md).
- **Run seven Linux demos.** Start with `titus demo orders`, `shop`, `database`, `batch`, `stock`, `api` or `stream`. The latter two demonstrate a local JSON service and a stream with a duplicate event.

## What is written in TITUS?

| Language | Role in 0.10.0 |
| --- | --- |
| **TITUS** (`.titus`) | [Parser](titus/core/parse.titus), [type checker](selfhost/src/check.titus), [compiler](selfhost/src/), [interpreter](selfhost/src/vm.titus), [converter](selfhost/src/convert.titus), applications and tests |
| C | [Native runtime](selfhost/runtime/), [database and cryptography bindings](titus/native/) |
| Python and Rust | [Export templates](selfhost/templates/) and [conversion examples](examples/quickstart/) |
| JavaScript, HTML and CSS | [Offline playground](playground/) and [editor integration](editors/vscode/) |
| Shell, PowerShell and Make | [Platform tests](selfhost/tests/), packaging and [build rules](selfhost/Makefile) |

Version 0.10.0 has **73 TITUS source files** outside the platform bundles. Run `git ls-files '*.titus' ':!platforms/**'` from the repository root to list them. GitHub’s Languages sidebar uses [Linguist](https://github.com/github-linguist/linguist), which does not yet recognize `.titus`.

## Performance on Linux x86-64

**0.10.0 release run on Debian 13.** Processing 10,000 signed and encrypted orders took **5.456 s with four workers** and **16.908 s with one**. That is **3.10× the throughput** on this workload (three trials per setting). The median for 50,000 price lookups was **12.656 ms** over 21 trials. [See the release measurements](benchmarks/release.tsv) or run `bash benchmarks/run.sh full` to test your machine. These figures compare TITUS configurations.

### Earlier measurements for comparison

| Task | Reference | Native 0.10 | What changed |
| --- | ---: | ---: | --- |
| 10,000 signed and encrypted orders in batches | 16.748 s with one worker | **5.739 s** with four | **2.92× throughput** on the same batch program |
| 50,000 lookups of one price by key | 17.909 ms on 0.9-dev | **14.492 ms** | **19.1% less elapsed time** |
| Build the signed order example with a ready runtime | 122.676 ms via C11 | **11.217 ms** direct | Both build paths use 0.10 |
| 256 cryptographic cycles without SQL | 434.389 ms on 0.9-dev | 469.845 ms | **8.2% slower** |

These are medians from the initial 0.10 preview on Debian 13, with 3, 21, 9 and 9 trials per variant respectively. The batch gain measures throughput. A single order has a different latency profile. A serial loop over 10,000 orders also took 1.1% longer than 0.9. [Inspect the samples, rerun the programs and see a second run](benchmarks/).

## Copy a program

Save this as `order.titus`. The database permission is visible, the quantity is bound to the SQL statement, and the same delivery ID can be retried.

```titus
allow database ":memory:"
db = database(":memory:")
db sql
  CREATE TABLE stock (units INTEGER)
db sql
  INSERT INTO stock VALUES (10)
quantity = 2
for each attempt in range(1, 4)
  status = once(db, "shop", "WEB-42")
    db sql
      UPDATE stock SET units = units - {quantity} WHERE units >= {quantity}
  print status
rows = db sql
  SELECT units FROM stock
print rows[0].units
```

```sh
titus check order.titus --json
titus run order.titus
titus build order.titus -o order
./order
```

Both runs print `applied`, `replay`, `replay` and `8`. For a real order, also check the payload, price and available stock as in [the signed example](examples/quickstart/04_orders_with_signature.titus).

### Verify two messages on Linux

```titus
keys = signing_keys()
proofs = sign_many(["A", "B"], keys.private, 2)
valid = verify_many(["A", "C"], proofs, keys.public, 2)
print valid[0]
print valid[1]
```

The first message is intact. The second was changed. Expect `True`, then `False`. See [encrypt a note](examples/quickstart/02_encrypt_note.titus), [sign a file](titus/apps/sign/) and [check a report](examples/quickstart/05_admin_report.titus).

### Check and convert

```sh
titus spec --json
printf 'print "ok"\n' | titus check --json -
titus convert examples/quickstart/01_sign_message.titus --to python
titus convert examples/quickstart/01_sign_message.py --to rust
titus convert examples/quickstart/01_sign_message.rs --to titus
```

All six directions work for the supported common subset. To include support files, add `--project NEW_DIRECTORY`. Running an exported Python or Rust project requires its own toolchain.

## Choose a distribution

The [five target jobs](docs/VALIDATION.md) ran the supplied compiler and a generated program on each system. Keep the matching `bin` and `lib` directories together. Use the appropriate folder under `platforms/`.

| Folder | First demo | Profile |
| --- | --- | --- |
| `linux-x86_64` | `bin/titus demo shop` | Full Linux profile, glibc 2.38+ |
| `linux-arm64` | `bin/titus demo shop` | Debian 13 ARM64 with zlib and Zstandard |
| `macos-arm64`, `macos-x86_64` | `bin/titus demo stock` | Desktop preview, not notarized |
| `windows-x86_64` | `.\bin\titus.exe demo stock` | Desktop preview for Windows x64 |

**Experimental.** Desktop previews support in-memory SQLite and omit the Linux cryptographic operations. HTTP is limited to loopback. Exception handling and dynamic operations cover part of 0.7. The [46 checked programs](VERIFICATION-0.10.md) do not guarantee compatibility with every application. Permissions do not provide OS isolation. Use trusted code and disposable data. No independent security audit has been performed.

The [0.7 reference](https://github.com/ddemangel/TITUS/tree/v0.7.0) retains the Python toolchain, browser Studio, bytecode, WASI and their tests. The [archived release](https://github.com/ddemangel/TITUS/releases/tag/v0.7.0) remains available.

[Manual](MANUAL.md) · [Change log](CHANGELOG.md) · [Validation](VERIFICATION-0.10.md) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)
