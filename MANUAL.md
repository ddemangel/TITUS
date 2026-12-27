# TITUS 0.7.0 • User manual

[Start in French](docs/GUIDE_FR.md) · [Project overview](README.md) · [Security](SECURITY.md)

## Start with a working example

Run `titus demo shop` for a signed order on the loopback interface or `titus new shop stationery` to copy its source. Use `titus run -` for trusted input on stdin. Relative file permissions then refer to the current directory. Use `titus convert source.titus --to python --project new-dir` to export a supported program and its helper sources. The same command accepts `.py` and `.rs` inputs and `--to rust` or `--to titus`. See the [five comparisons](examples/README.md) and [supported subset](docs/PORTABILITE_FR.md).

## Verify a portable program

`titus verify program.titus` executes the TITUS interpreter and compares its UTF-8 output with `bytecode`, `c11`, `direct`, `python`, `rust` and `roundtrip`. The last path converts TITUS to Python to Rust and back to TITUS, then executes the recovered program. Only `rust` requires Cargo. Its first build can fetch dependencies. Use the Python installation of TITUS. The standalone frozen CLI does not offer this command.

- Add `--expect receipt.txt` to check against an independent expected output. CRLF and LF match. Other whitespace, including a final newline, matters.
- Use `--engines bytecode python roundtrip` to run four paths with CPython alone. The TITUS interpreter is always the reference. A missing requested tool, failed assertion, nonzero exit, or difference fails the check. Diagnostics identify the first different line without echoing program output.
- Write a business check such as `ensure(len(sales) == 1, "Expected one order")`. The portable form is a standalone statement with a boolean expression and a literal message. It remains active in optimized builds.
- Use only trusted, small examples with deterministic output. The portable profile permits SQLite in memory. Verification copies declared adjacent regular input files ending in `.txt`, `.csv`, `.json` or `.bin` into temporary workspaces, up to 48 MiB total. For the file report select `--engines bytecode python rust roundtrip`. File hashing needs the dynamic TITUS engines.
- Each program has 30 seconds to run. The comparison accepts up to 1 MiB per output. Temporary directories provide fresh inputs. Programs and build tools still have the ordinary permissions of the invoking user. Test individual inputs and results explicitly. Matching output cannot establish full equivalence or production safety.

## 1. Run a trusted file

Use Python 3.11+ and a recent binary distribution of `cryptography`. From the directory containing `pyproject.toml`, create a virtual environment and install the project.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
titus --version
titus examples/math.titus
```

The example prints a total of 55, Fibonacci number 6765 and `ok`. Both `python -m titus run file.titus` and `titus file.titus` start the interpreter. In a checkout, `python3 titus.py examples/sign.titus` also works after installing the dependencies.

## 2. Expressions and flow

Save UTF-8 files with a `.titus` extension. Use spaces, two per level by convention. A line beginning with `#` is a comment. Names use ASCII letters, digits and underscores and cannot start with a digit. Text can contain any ordinary Unicode characters. Double a quote inside a string to insert it. Double braces for literal braces.

```titus
function double(n)
  return n * 2

prices = [3, 5, 7]
append(prices, 8)
total = sum(prices)
print "Total = {total}"
for each price in prices
  if price >= 5
    print double(price)
  else
    print "Small"
```

- Assignment uses `=`. Equality uses `==`. Other comparisons are `!=`, `<`, `<=`, `>` and `>=`.
- From lowest to highest precedence, use `or`, `and`, comparisons, `+ -`, `* /`, then unary `not` and `-`. Use parentheses for grouping. Logical operators short-circuit.
- `range(start, end)` excludes the end. Lists are zero-indexed. Negative indexes are rejected.
- `true` and `false` display as `True` and `False`. Text concatenation uses `+`.
- `print "{user.name}"` accepts names and field paths. Store a calculation or an indexed value in a variable before interpolating it.

## 3. Data and functions

```titus
type Item
  title: text
  count: number
  tags: list of text

function restock(item, amount)
  item.count = item.count + amount
  return item.count

book = Item("Notebook", 2, ["blue"])
print restock(book, 3)
print "{book.title} × {book.count}"
```

Fields are positional at construction. Declare referenced record types earlier. Lists and records share updates through aliases. For portable code, use homogeneous lists and pass any external values to functions explicitly. End a native function with a return value. The compiler specializes each function for the types used at call sites. Every native function needs a call site.

## 4. SQLite

Declare a file with `allow database "orders.db"` or start with `allow database ":memory:"`. A relative path is resolved from the source directory. Use a single indented SQLite statement after `db sql`. For a result, use `rows = db sql` or `return db sql` and put the statement on the following lines.

[shop.titus](examples/shop.titus) shows a complete example. A reference such as `{item.title}` binds a value. Keep it outside SQL quotes. Table and column names are fixed in the source. Raw placeholders, multiple statements and parameter references inside SQL quotes are rejected. Supported statement families are `CREATE TABLE` with explicit columns, `DROP TABLE`, `SELECT`, `INSERT`, `UPDATE` and `DELETE`. Use simple queries and unique result column names.

The compiler builds a schema in memory from the program's table declarations. All database handles share this compile-time model. Runtime schema drift can still cause an error. For a persistent database, use `CREATE TABLE IF NOT EXISTS` when appropriate. Ordinary SQL statements commit separately. For local, retryable groups of single-row writes use [once](#11-local-sqlite-retries).

### Checking a snapshot

`titus check source.titus --against snapshot.db` first performs the normal native check. It then compares each declared ordinary table with the same table in the main schema of a trusted SQLite backup. The program can contain exactly one distinct literal database target. This option requires SQLite 3.37+ in Python. It does not execute the program, connect to its declared database automatically, apply a migration or inspect business rows. The caller supplies the snapshot path relative to the working directory. File names inside the TITUS program remain relative to its source.

Use only a complete, closed, **unchanging** standalone backup. SQLite is opened with `mode=ro&immutable=1`. A visible WAL, shared memory or rollback journal alongside the snapshot causes the command to fail. Do not remove sidecars to make a check pass. Take a consistent backup via SQLite instead. The tool cannot detect every concurrent writer or a previously incomplete copy.

The comparison uses `table_list` and `table_xinfo`. It checks column order, spelling, declared types, reported nullability, default SQL text, primary key positions, generated/hidden flags and STRICT / WITHOUT ROWID. It ignores other tables and does not compare indexes, triggers, foreign keys, CHECK constraints, collations, generated expressions, business values or migration history. It can flag harmless differences, such as a column moved in a query with explicit names. It assumes persistent tables have already been created. Missing tables, conflicting declarations and a mismatch produce a non-zero exit code. The compared types are declarations, not checks on the values of individual rows.

Try `titus demo schema`. To inspect its programs, run `titus new schema trial`. Run `titus trial/setup.titus` once in this new trial, then `titus check trial/before.titus --against trial/orders.db` and `titus check trial/main.titus --against trial/orders.db`. The first check should fail and the second should pass. The ordinary check without the option retains its existing behavior.

## 5. Built-ins

| Expression | Result |
|---|---|
| `print value` or `print(a, b)` | Write a line |
| `len(value)` | List length or number of Unicode code points in text |
| `append(items, value)` | Update a list in place |
| `sum(items)` | Sum numeric items with overflow checks in native code |
| `text(value)`, `number(text)` | Display text or parse a decimal |
| `read_lines(path)` | Read UTF-8 lines with `allow read` |
| `secret(value)` | Mask normal display as `<secret>` |
| `database(path)` | Open the authorized SQLite database |
| `signing_keys()` | Generate a private handle and public key for ML-DSA-65 |
| `sign(message, keys.private)` | Produce a hex signature |
| `verify(message, proof, keys.public)` | Return a boolean |
| `encryption_keys()` | Generate a separate ML-KEM-768 pair |
| `encrypt(message, keys.public)` | Return a randomized TITUS envelope |
| `decrypt(box, keys.private)` | Return authenticated text or raise an error |
| `save_key("name.pem", keys.private)` | Write a new encrypted file with `allow key` |
| `load_signing_keys("name.pem")`, `load_encryption_keys("name.pem")` | Restore a matching pair |

## 6. Keep a test key across two processes

Run this in a fresh temporary directory. The environment value must be 64 lowercase hex characters encoding 32 random bytes. The following example discards access when the variable is unset. Use a secret manager for any key you intend to retain.

```bash
work="$(mktemp -d)"
cp examples/save.titus examples/load.titus "$work/"
export TITUS_KEY_PASSWORD="$(python -c 'import secrets; print(secrets.token_hex(32))')"
titus "$work/save.titus"
titus "$work/load.titus"
unset TITUS_KEY_PASSWORD
```

The loader prints `True`. Saving again refuses to overwrite a file. Keep the password separate from encrypted files. For file permissions, rotation and the format, see [CRYPTO.md](docs/CRYPTO.md).

## 7. Errors

```titus
try
  db = database("undeclared.db")
catch error
  print "Blocked — {error}"
```

The interpreter catches runtime failures. Structural errors such as invalid indentation stop the parse. Native errors stop the executable and include a source line where available. CLI exit codes are 0 for success, 1 for a program or build failure and 2 for invalid command syntax.

## Engine coverage

| Feature | Interpreter and CPython bytecode | Native C11 and direct |
|---|---|---|
| Numbers | Decimal arithmetic with Python's decimal context | Signed 64-bit integers, checked `+ - *` |
| Division, decimals, `number` | Yes | Use the interpreter or bytecode |
| Functions | Includes passing functions as values | Direct calls, typed return required |
| Records | Named fields and type checks | Up to 64 fields, no recursive types |
| Lists | Dynamic, shared | Integers, text or records of a single type |
| SQLite | Integers bound as integers, fractions as floating point | Plain `INTEGER`, `INT` and `TEXT` results, up to 64 fields |
| Missing SQL values | Error | Error |
| `try/catch` and `read_lines` | Yes | Use the interpreter or bytecode |
| ML-DSA, ML-KEM and key storage | PyCA, POSIX key files | OpenSSL 3.5+, POSIX key files |
| Secrets | Masked display | Masked display |
| Database and key paths | Resolved during execution | Resolved at build time and embedded as absolute paths |

### Text packets and memory

`pack_text(text)` and `unpack_text(packet)` are available in the interpreter, bytecode and both local native backends. Native builds using them need zlib with `uncompress2`. Packets use UTF-8, a 16 MiB decoded limit and either a `tp1r:` raw marker or a `tp1z:` length and hex-encoded zlib data. The raw marker adds five bytes. Only compress non-sensitive data, and unpack only known packet fields. Stored data and crypto operations are unchanged by default.

`for each i in range(a, b)` now streams integers in the dynamic engines. Assigning the range to a variable still builds a mutable list.

## 8. Native builds

`titus build app.titus --backend direct --incremental -o app-1` caches the fixed runtime object for local direct executables. Use a new destination such as `app-2` after editing the program. The cache key covers the target, compiler driver and version, compilation flags, selected features and preprocessed runtime with headers. Every build still checks your program, generates assembly, assembles it and links against the selected libraries. A damaged entry is recompiled. The private directory `~/.cache/titus-direct-v1` stores runtime objects and can be removed between builds. Trust your local toolchain and cache. Use the default uncached build when changing compiler plugins or wrappers.

`titus check` now stops after type checking and SQL analysis. Each SQL statement in the interpreter prepares its syntax on first execution and binds the current values on every iteration.

The native expression parser and the C11 emitter run TITUS code. `python tools/build_core.py -o titus-core` rebuilds those stages from source and verifies matching translations. `TITUS_NATIVE_CORE="$PWD/titus-core" titusc examples/math.titus -o local-math` selects the trusted binary. Python still drives compilation.

`--compact` trims unused native sections on Linux and macOS and packs large, profitable constant string segments. Decompression adds work. `--provider rustcrypto` is optional for ephemeral keys only. It links a trusted static library selected by `TITUS_RUSTCRYPTO_LIB`. Persistent keys and `once` require the default OpenSSL provider. [Build details](docs/PERFORMANCE_FR.md).

Use a C11 compiler with GCC/Clang overflow built-ins. SQL requires SQLite 3.31+ and PQ requires OpenSSL 3.5+ headers and libcrypto. Native programs can be built with `titus build source.titus -o path/to/output` or `titusc source.titus`. The output directory must exist. The adjacent C translation unit is retained. A failed C compilation leaves earlier outputs in place. Use a new destination for each project.

`titus check` only checks the native subset. It does not execute the program, invoke the C compiler, check the installed crypto provider or verify the real database. Override `CC`, `CPPFLAGS`, `CFLAGS`, `LDFLAGS`, `SQLITE_LIB` or `CRYPTO_LIB` in a trusted build environment when needed. For example, `CRYPTO_LIB=-lcrypto` selects the usual library.

### Direct native code generation

`titusc source.titus --backend direct` creates `source.direct`. With `-o path` it creates the named file. Each direct output needs a new path in a directory that supports hard links. The original C11 route remains the default. The direct route shares the checked representation with C11 and emits assembly for the application. A fixed C bridge reuses the runtime. Building an executable still uses a local GCC or Clang driver, assembler, linker and the libraries selected by the program. Python runs the compiler. Neither kind of executable needs Python at run time.

Use `-S` or `--emit-asm` to stop at assembly generation with no external build tool. The default output is `source.s`. With this mode only, `--target` accepts `linux-x86_64`, `linux-arm64`, `macos-x86_64` or `macos-arm64`. Paths for databases and keys are resolved on the build host. Assemble and link on the intended platform with an appropriate runtime. The direct route is experimental. See the [validation matrix](docs/VALIDATION.md) before choosing a target.

`titus demo compiler` builds and runs a signed order with both native code generators and compares each result with the interpreter. This check is separate from `titus demo all` because it requires the native toolchain, SQLite and OpenSSL 3.5+. Use `titus demo compiler --source` to read the application.

### CPython application archives

Run `titusc source.titus --backend bytecode` and `python -I source.pyz`. The archive embeds TITUS runtime modules and compiled application bytecode for the building CPython major and minor version. Install cryptography in the executing environment for the crypto functions. Relative data paths use the archive directory. Inputs stay separate from the archive. Local module locks are checked during the build where applicable. Use trusted code. This dynamic path does not run the native SQL type checker.

### Standalone cross targets

With Zig installed, use `--target wasm32-wasi` or `--target windows-x86_64` on C11-compatible programs without SQLite, receipts or cryptography. To try the first target, use `node tools/run_wasi.mjs program.wasm` on Node.js 22+. The build accepts a custom `TITUS_ZIG` command. Windows output is experimental. Use new paths on a filesystem with hard links for cross and bytecode builds.

## 9. Development

Run `python tools/canary.py` for a portable smoke test. Add `--native` for code generation and execution. `make test` runs the broader suite. `make sanitize` runs the same tests with native memory instrumentation. The [validation notes](docs/VALIDATION.md) distinguish local results and hosted checks.

## 10. Experimental features

The release includes an offline editor, demos, an installer and source code for the VS Code extension. Run `titus demo --source`, `titus demo all`, `titus new orders example-order` or `titus play`. The interpreter now supports the following built-ins. Function names introduced here can be shadowed by existing user code.

| Area | Interface | Details |
|---|---|---|
| Structured data | `json_parse`, `json_text`, `csv_parse`, `csv_text` | JSON numbers use Decimal, duplicate keys fail, CSV values are strings with a header. Use a quoted string index for a non-identifier field. |
| Files | `read_text`, `read_csv`, `read_json`, `read_base64` and their `write_` counterparts | Declare `allow read "name"` or `allow write "name"`. The new file functions accept up to 48 MiB. Writes require an exact filename and exclusive creation. |
| Digests | `sha256(text)`, `file_sha256(path)` | Hex digest of UTF-8 bytes or exact file bytes. |
| HTTP | `get_json(url)`, `post_json(url, value)` | Declare `allow network "api.example.com"` for default HTTPS or an exact origin. Explicit ports are matched. Plain HTTP is limited to 127.0.0.1. No redirects. JSON limit 1 MiB. |
| Parallel reads | `job = get_json_async(url)`, `wait(job)` | Up to four workers and sixteen outstanding jobs per run. Each job is consumed once. |
| Ordered streaming | `get_json_stream(urls, 4)` | All origins checked before dispatch. One pass in input order with a window of 1–4 responses. The URL list may contain more than sixteen entries. |
| Completion and cancellation | `i = wait_any(jobs)`, `wait(jobs[i])`, `cancel(job)` | Lowest completed index, starting at zero. Only `wait` consumes a result. A successful cancellation consumes a queued job. If it returns false the caller can still wait. |
| Ordered parallel reads | `get_json_many(urls)` | Checks every origin before dispatch. Shares the four workers and sixteen outstanding jobs with async reads. Returns values in input order. On failure it cancels queued reads and waits for running ones. |
| Development API | `serve_json(origin, handler, count)` | A loopback-only origin must be allowed with `allow listen`. The handler receives method, path and body. A record with just status and data sets the HTTP status. Zero requests means serve until interruption. |
| Conditions | `ensure(test, message)` | Both engines stop on false, or use an interpreter catch block. Native builds also support `sum(range(start, end))` with checked accumulation. |
| Local modules | `titus pkg add prices.titus`, `titus pkg check`, `use prices` | Run package commands next to the main file. A module exports top-level types and functions. Both engines verify the project lock when loading it. |

Browser restrictions and complete application walkthroughs appear in the [French workshop](docs/ATELIER_FR.md). Studio uses the same parser and interpreter under WebAssembly with an in-memory SQLite database and a separate Noble crypto provider. The CLI keeps the PyCA provider. File I/O, network, local packages and persisted keys require a local installation. Native code generation still requires the build toolchain.


## 11. Local SQLite retries

Use `status = once(db, "tenant/action", id)` with an indented list of one or more `db sql` write statements on the same connection. TITUS opens an immediate transaction and binds integer and text parameters. Each write must affect exactly one direct row. One row per statement commits the entire block and the receipt together. A repeated ID with the same prepared SQL and values returns `replay`. Conflicting content raises an error. When a write affects zero rows, the entire block rolls back and the captured result is `rejected`. Omit the assignment for an error on zero rows. Successful first applications return `applied`. Multiple affected rows or SQL failures always raise an error.

Both IDs are text of 1 through 256 UTF-8 bytes with no NUL. The receipt key is the pair of scope and request. Store both effects and receipts in the same persistent database when retries must survive restart. Native builds using this block need SQLite and OpenSSL libcrypto. See [the complete examples and operational limits](docs/CAS_REELS.md).
