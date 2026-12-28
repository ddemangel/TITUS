<p align="center"><img src="assets/titus.webp" width="160" alt="Titus is the ultimate simplicity"></p>

# TITUS

**TITUS IS THE ULTIMATE SIMPLICITY** · *Write less. Build safer.*

[**TITUS 0.7.0**](https://github.com/ddemangel/TITUS/releases/tag/v0.7.0) · Experimental · [Download the offline shop](https://github.com/ddemangel/TITUS/releases/download/v0.7.0/TITUS-Boutique.html) · [Download Studio](https://github.com/ddemangel/TITUS/releases/download/v0.7.0/studio.html) · [Latest release](https://github.com/ddemangel/TITUS/releases/latest)

**The customer clicked three times. How many orders did you ship?** TITUS is a programming language with bound SQL parameters, signed messages and local transactions that survive retries.

**Try it in 10 seconds** · Open [TITUS-Boutique.html](TITUS-Boutique.html) from the extracted download. Order two notebooks, then retry twice. You should see **1 order, €13.00 and 8 notebooks left**. Change the quantity after signing to see the signature rejected. The shop runs locally with disposable data. On GitHub, download the HTML before opening it.

[Five runnable examples in three languages](examples/README.md) · [TITUS ↔ Python ↔ Rust](#move-between-titus-python-and-rust) · [Guide en français](docs/GUIDE_FR.md) · [Manual](MANUAL.md)

## Paste your first program

Open [titus/studio.html](titus/studio.html) locally, replace the code with this block and run it. Change `2` to `3` and run again. Each run starts with a fresh database.

```titus
allow database ":memory:"
db = database(":memory:")
db sql
  CREATE TABLE stock (units INTEGER)
db sql
  INSERT INTO stock VALUES (10)
quantity = 2
for each delivery in range(1, 4)
  status = once(db, "shop", "WEB-42")
    db sql
      UPDATE stock SET units = units - {quantity} WHERE units >= {quantity}
  print status
rows = db sql
  SELECT units FROM stock
print rows[0].units
```

You get `applied`, `replay`, `replay` and `8`. The receipt and the stock change commit together in SQLite. Keep the **exact ID** across retries. A trailing space creates a different ID. With a file database the receipt also survives a restart. Remote payments and shipping require their own retry protection.

### Run the signed shop API

For a real local client and server, open a terminal in the source directory on macOS or Linux with Python 3.11+ and venv. The first install downloads dependencies and takes longer than the offline demo.

```bash
python3 install.py
source .venv/bin/activate
titus demo shop
```

The server checks the signature, looks up the price and commits the order. The demo also tries a modified message (403) and a newly signed change using the same ID (409). See the [server](titus/apps/shop/server.titus), [client](titus/apps/shop/client.titus) and [setup](titus/apps/shop/setup.titus). Run `titus new shop my-shop` to keep a copy.

### Test the same order across languages

With the Python installation above, run this from the source directory. No Rust or C toolchain is required for this first check.

```bash
titus verify examples/quickstart/04_orders_with_signature.titus --expect examples/quickstart/04_orders_with_signature.txt --engines bytecode python roundtrip
```

Expect `PASS 4 executions and expected file agree`. The interpreter, bytecode, generated Python and TITUS recovered via Python and Rust must all match the [expected receipt](examples/quickstart/04_orders_with_signature.txt). The program also checks the number of orders with `ensure`. Change `quantity = 2` to `quantity = 3` in a copy and the original receipt will fail at line 7. The correct stock is now 7 and the total is 1,950 cents.

To **execute all seven paths**, including C11, direct assembly and a real Rust release build, use the following command on a supported Linux or macOS host with [native dependencies](#compile-a-program) and Cargo installed.

```bash
titus verify examples/quickstart/04_orders_with_signature.titus --expect examples/quickstart/04_orders_with_signature.txt
```

Use trusted deterministic examples in the [portable subset](MANUAL.md#verify-a-portable-program). Agreement covers this input and its printed results. Compare public outcomes such as signature validity, since newly generated keys vary on every run.

### Sign a file and verify it

Paste this into the terminal at the root of the installed checkout. `allow read` names the one file used here. The program signs a SHA-256 digest and checks the file again. Expect `True`. The signing key lasts for this run.

```bash
titus run - <<'TITUS'
allow read "README.md"
author = signing_keys()
digest = file_sha256("README.md")
proof = sign(digest, author.private)
print verify(file_sha256("README.md"), proof, author.public)
TITUS
```

For an example with a detached signature and a password-protected key, run `titus demo sign`. A verifier needs a trusted copy of the public key.

### Encrypt a note

Paste into Studio. Only the comparison result is printed. Expect `True`.

```titus
recipient = encryption_keys()
note = "Pickup at 17h, Menton"
envelope = encrypt(note, recipient.public)
print decrypt(envelope, recipient.private) == note
```

### Look up a product with an apostrophe

```titus
allow database ":memory:"
db = database(":memory:")
db sql
  CREATE TABLE products (label TEXT, cents INTEGER)
label = "Carnet d'été"
db sql
  INSERT INTO products VALUES ({label}, 650)
rows = db sql
  SELECT cents FROM products WHERE label = {label}
print rows[0].cents
```

Expect `650`. Keep `{label}` outside quotes. SQLite receives the value separately. `allow database ":memory:"` grants access to the in-memory database. `allow read "events.txt"` names a file. See [the report example](examples/quickstart/05_admin_report.titus) for a file permission in use. Run trusted programs only.

## Move between TITUS, Python and Rust

`titus convert` supports **all six directions** for a [shared subset](docs/PORTABILITE_FR.md). Follow one signed order through three real source files. Use the activated environment above, fresh destination names and a recent stable Rust toolchain with Cargo. The first Cargo build downloads dependencies.

```bash
titus convert examples/quickstart/04_orders_with_signature.titus --to python --project py-shop
python py-shop/main.py
titus convert py-shop/main.py --to rust --project rust-shop
(cd rust-shop && cargo run --release --locked)
titus convert rust-shop/src/main.rs --to titus -o recovered.titus
titus recovered.titus
```

All three end with `8`, `1`, `1300` for remaining stock, order count and cents. Edit the price in the Rust source and convert back to try a different sale. `--project` supplies supporting code for SQLite, signing and encryption. Rust runs without Python. Conversion reads source, never executes it. Unsupported syntax produces a diagnostic. Frameworks, HTTP servers and arbitrary dependencies are outside this first version.

MIT · [Security model](SECURITY.md) · [Use cases](docs/USAGES_FR.md) · [Roadmap and evidence](docs/ROADMAP_FR.md)

## Why try TITUS?

| When this happens | What the program can do | Try it after installation |
|---|---|---|
| A warehouse receives the same order three times | Keep 8 of 10 items after a single reservation of 2. A local `once` block commits its receipt and its SQL writes together. | `titus demo stock` |
| A migration swaps billing and delivery columns | Compare declared columns with a closed SQLite snapshot before running the native program. | `titus demo schema` |
| Someone edits an approved instruction | Verify the signed text before queuing the action. | `titus demo agent` |
| A monitoring system receives a duplicate report | Fetch 25 reports four at a time, store compressed text using bound SQL, then restore and check 24 unique reports. | `titus demo stream` |
| A sensor resends a file after a restart | Read CSV and JSON, ignore duplicates and report the same 1.35 kWh twice. | `titus demo meter` |

A single source can run in the interpreter and, within the native subset, compile to C11 or direct x86-64 / ARM64 assembly. Native applications start without Python. A separate CPython bytecode target covers dynamic features such as decimal division and JSON. [Choose a build](MANUAL.md#engine-coverage).

The retry guarantee covers writes on one SQLite connection. Remote delivery needs its own acknowledgement and deduplication. Use trusted test programs and synthetic data while TITUS is experimental.

## Try the original signed order

Run `titus demo` for the [original order program](titus/apps/orders/main.titus) and `titus play` to open Studio. The program rejects a change from 2 to 20, encrypts the accepted order and stores it with a bound parameter. To use an existing virtual environment, install with `python -m pip install .`. The interpreter uses [PyCA cryptography](https://cryptography.io/en/stable/).

## Compile part of TITUS with TITUS

The native [expression parser](titus/core/parse.titus) and [C11 code generator](titus/core/emit.titus) are now written in TITUS. Both run in ordinary builds. With a C toolchain, rebuild the two passes, compare consecutive translations and run a local data collection demo.

```bash
python tools/build_core.py -o titus-core
TITUS_NATIVE_CORE="$PWD/titus-core" titusc examples/math.titus -o local-math
./local-math
titus demo stream
titus demo stream --source
```

### What is written in TITUS?

| Component | Implementation in 0.7.0 |
|---|---|
| Compiler | TITUS parses native expressions and emits C11 application code. [Python](titus/compiler.py) handles type checking, SQL preparation and orchestration. The [direct emitter](titus/direct.py) and [bytecode backend](titus/bytecode.py) use Python. The native runtime is C. |
| Source converter | [Python](titus/convert.py) reads and writes the portable TITUS, Python and Rust subsets. Generated projects use [Python](titus/portable.py) or [Rust](titus/port/src/lib.rs) support code as needed. |
| Interpreter | [Python](titus/interpreter.py) executes TITUS programs. Offline Studio embeds Python via WebAssembly. |

TITUS is partially self-hosted. The [build guide in French](docs/PERFORMANCE_FR.md) covers the optional native core, text compression, bounded requests and the experimental RustCrypto provider. OpenSSL remains the default native provider.

## Compile directly to native code

Try the recursive Fibonacci example on Linux or macOS with a local GCC or Clang toolchain. Use a fresh destination for each direct build.

```bash
titusc examples/math.titus --backend direct -o calculation
./calculation
```

For repeated direct builds, add `--incremental` and choose a new `-o` each time. The compiler can reuse the fixed runtime object after you change the program. It still checks, assembles and links your source. [Cache details](MANUAL.md#8-native-builds).

The result includes `6765`. The executable runs without Python. TITUS generates assembly for the application. The system tools assemble it, build the shared runtime from its fixed C sources and link the program. Inspect the assembly with `titusc examples/math.titus -S`. The existing `titusc examples/math.titus` command still emits C11.

For a signed order stored in SQLite, run `titus demo compiler`. It compares all three execution paths and requires OpenSSL 3.5+ and SQLite development libraries. [Compiler guide in French](docs/COMPILATEUR_FR.md) · [Native builds](MANUAL.md#8-native-builds)

## SQL parameters are part of the language

```titus
allow database ":memory:"
db = database(":memory:")
db sql
  CREATE TABLE users (name TEXT NOT NULL)
db sql
  INSERT INTO users VALUES ('Alice'), ('Bob')

name = "Alice"
rows = db sql
  SELECT name FROM users WHERE name = {name}
print len(rows)
```

`{name}` becomes a bound parameter. SQLite receives the query and the value separately. In [the shop example](examples/shop.titus), searching for Alice returns one row. An input that looks like SQL returns zero. The compiler also checks SQL against the schema declared in your program before creating the executable.

## Catch swapped columns before deployment

Two text columns changed places in the order table. An insert without a column list still succeeds, but a parcel for Nice goes to Paris. Run `titus demo schema` to reproduce the mistake on disposable data and see the corrected program.

If you have a **closed, standalone backup** of an existing SQLite database, add the optional `--against` flag to the native check. The two commands below stand for a check and a subsequent build. The build runs only if the check succeeds.

```bash
titus check orders.titus --against snapshot.db && titus build orders.titus
```

The check compares declared column layouts using metadata. It executes no TITUS statements and writes no user rows. Use named columns for inserts. The comparison is strict about order even when the query names the columns. It requires SQLite 3.37+ in Python and one literal database target. [Scope and limitations](MANUAL.md#checking-a-snapshot) · [Guide en français](docs/GUIDE_FR.md#avant-une-migration)

## See a single change invalidate a signature

```titus
keys = signing_keys()
order = "Pay Alice 10 euros"
proof = sign(order, keys.private)

print verify(order, proof, keys.public)
print verify("Pay Alice 1000 euros", proof, keys.public)
print keys.private
```

```text
True
False
<secret>
```

The same source runs in the interpreter and both native modes. The private key is an opaque handle. TITUS keeps raw private bytes out of ordinary program output.

## What happens if an order arrives three times?

An order reserves two items from a stock of ten. Processing it three times leaves four items. Keeping a receipt for the order leaves eight. Run `titus demo stock` to see both programs.

```titus
allow database ":memory:"
db = database(":memory:")
db sql
  CREATE TABLE stock (item TEXT PRIMARY KEY, units INTEGER)
db sql
  INSERT INTO stock VALUES ('A5', 10)

quantity = 2
for each order in ["order-42", "order-42", "order-42"]
  once(db, "shop-7/dispatch", order)
    db sql
      UPDATE stock SET units = units - {quantity}
      WHERE item = 'A5' AND {quantity} > 0 AND units >= {quantity}

rows = db sql
  SELECT units FROM stock WHERE item = 'A5'
print rows[0].units
```

The optional `once` block commits its receipt and the local writes in one SQLite transaction. Each statement must directly affect one row. An identical request is skipped. Changed statements or values under the same key raise an error. Use a persistent database to keep receipts after restart. External services require their own retry handling. See [the precise contract](MANUAL.md#11-local-sqlite-retries).

## More examples

| Run | What to look for |
|---|---|
| `titus demo schema` | Check a closed SQLite snapshot for column changes before writing |
| `titus demo database` | Import a CSV file, then query a local SQLite database |
| `titus demo sign` and `titus demo vault` | Verify a file and recover encrypted bytes |
| `titus demo audit` | Detect a change to a measurement report |
| `titus demo api` | Try a local JSON service on the loopback interface |
| `titus demo cases` | Compare five before-and-after programs in fresh databases |

The quota example models an application with a fixed budget of 100 units. It is an optional program. Running TITUS requires no AI account, credit balance or model. Use `titus new budget my-budget` to edit both versions. [French workshop](docs/ATELIER_FR.md) · [VS Code extension](editors/vscode/README.md)

## Post-quantum building blocks

```titus
recipient = encryption_keys()
box = encrypt("Meet me in Menton", recipient.public)
print decrypt(box, recipient.private)
```

| Need | TITUS feature | What it does |
|---|---|---|
| Detect a modified message | `sign` and `verify` | ML-DSA-65 signs UTF-8 bytes |
| Send a confidential message | `encrypt` and `decrypt` | ML-KEM-768 establishes a secret, HKDF-SHA-256 derives the AES-256-GCM key |
| Keep a private key across runs | `allow key`, `save_key` and the two loaders | Encrypted PKCS#8 files with restricted access on POSIX |
| Review file access | `allow database`, `allow read` and `allow key` | Declarations identify the resources the program requests |

Read the [envelope and key format](docs/CRYPTO.md) before exchanging data. TITUS is experimental and has no independent security audit or certification. Programs declare their own permissions. Only run trusted sources. A signature is meaningful when the verifier already trusts the public key.

## One example that connects all three

[orders.titus](examples/orders.titus) encrypts an order, signs the envelope and stores both the envelope and its signature using SQLite parameters. The reader verifies the signature before decrypting. The final check changes the envelope and prints `False`. The example uses fresh keys and an in-memory table so you can rerun it freely.

## Compile a program

The native backend uses GCC or Clang. It links SQLite for SQL, OpenSSL libcrypto for `once` receipts and OpenSSL **3.5 or later** for post-quantum functions. A generated executable uses system libraries and runs without Python.

```bash
titus check examples/shop.titus
titus build examples/shop.titus
./examples/shop
titusc examples/sign.titus
./examples/sign
```

See the [engine comparison](MANUAL.md#engine-coverage) for language differences. The [French guide](docs/GUIDE_FR.md) includes setup for Homebrew.

## Compile a data import

```bash
titus new meter readings
titusc readings/main.titus --backend bytecode
python -I readings/main.pyz
python -I readings/main.pyz
```

The second run keeps the same two readings. The generated archive includes the TITUS runtime and expects the same CPython major and minor version. Leave `events.csv` and `rules.json` beside it. [Try a conflicting input](docs/USAGES_FR.md).

## Interactive demo

Open `titus/studio.html` for the editable offline environment or `TITUS-Demo.html` for the original guided activities. Open `TITUS-Boutique.html` to try the shop. Build all three with Node.js 22+.

```bash
npm ci --prefix playground --ignore-scripts
npm run build --prefix playground
```

The original page runs three guided scenarios in French and English. It uses Noble, Web Crypto and WebAssembly SQLite locally. Edit the values and download a runnable `.titus` program. The page is self-contained after the build. Studio uses the interpreter in WebAssembly and keeps keys in memory.

## Check a change

```bash
python -m pip install -e ".[dev]"
python -m unittest discover -s tests -v
python tools/canary.py --native
python tools/once_canary.py
make direct
python tools/contract.py
python tools/check_conversion.py
```

The conversion check uses Cargo. The full suite requires a native toolchain with SQLite and OpenSSL 3.5+. It includes cross-engine signatures, ciphertext, persistent keys, type checks, memory checks and SQL regression cases. [Validation notes](docs/VALIDATION.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

Copyright © 2026 Damien Demangel. [MIT license](LICENSE).
