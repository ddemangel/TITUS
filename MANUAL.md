# TITUS 0.2 • User manual

[Start in French](docs/GUIDE_FR.md) · [Project overview](README.md) · [Security](SECURITY.md)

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

The compiler builds a schema in memory from the program's table declarations. All database handles share this compile-time model. Runtime schema drift can still cause an error. For a persistent database, use `CREATE TABLE IF NOT EXISTS` when appropriate. Each successful statement is committed separately. Multi-statement transactions are outside this release.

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

| Feature | Interpreter | Native C11 |
|---|---|---|
| Numbers | Decimal arithmetic with Python's decimal context | Signed 64-bit integers, checked `+ - *` |
| Division, decimals, `number` | Yes | Use the interpreter |
| Functions | Includes passing functions as values | Direct calls, typed return required |
| Records | Named fields and type checks | Up to 64 fields, no recursive types |
| Lists | Dynamic, shared | Integers, text or records of a single type |
| SQLite | Integers bound as integers, fractions as floating point | Plain `INTEGER`, `INT` and `TEXT` results, up to 64 fields |
| Missing SQL values | Error | Error |
| `try/catch` and `read_lines` | Yes | Use the interpreter |
| ML-DSA, ML-KEM and key storage | PyCA, POSIX key files | OpenSSL 3.5+, POSIX key files |
| Secrets | Masked display | Masked display |
| Database and key paths | Resolved during execution | Resolved at build time and embedded as absolute paths |

## 8. Native builds

Use a C11 compiler with GCC/Clang overflow built-ins. SQL requires SQLite 3.31+ and PQ requires OpenSSL 3.5+ headers and libcrypto. Native programs can be built with `titus build source.titus -o path/to/output` or `titusc source.titus`. The output directory must exist. The adjacent C translation unit is retained. A failed C compilation leaves earlier outputs in place. Use a new destination for each project.

`titus check` only checks the native subset. It does not execute the program, invoke the C compiler, check the installed crypto provider or verify the real database. Override `CC`, `CPPFLAGS`, `CFLAGS`, `LDFLAGS`, `SQLITE_LIB` or `CRYPTO_LIB` in a trusted build environment when needed. For example, `CRYPTO_LIB=-lcrypto` selects the usual library.

## 9. Development

Run `python tools/canary.py` for a portable smoke test. Add `--native` for code generation and execution. `make test` runs the broader suite. `make sanitize` runs the same tests with native memory instrumentation. The [validation notes](docs/VALIDATION.md) distinguish local results and hosted checks.
