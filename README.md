<p align="center"><img src="assets/titus.webp" width="216" alt="Titus is the ultimate simplicity"></p>

# TITUS

**Write a query, sign a message or encrypt a note in a few readable lines.** TITUS is a small programming language with a Python interpreter and a compiler that produces native executables through C11.

[Guide en français](docs/GUIDE_FR.md) · [English manual](MANUAL.md) · [Interactive demo](#interactive-demo) · [Publish your repository](docs/PUBLICATION_FR.md) · [Security model](SECURITY.md)

**v0.2.0** · Experimental · MIT · Python 3.11+ · Native target tested on Linux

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

The same source runs in both engines. The private key is an opaque handle. TITUS keeps raw private bytes out of ordinary program output.

## Try it locally

From a source checkout on Linux or macOS, use a fresh Python environment.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
titus examples/sign.titus
titus examples/encrypt.titus
titus examples/shop.titus
titus examples/orders.titus
python tools/canary.py
```

The interpreter uses [PyCA cryptography](https://cryptography.io/en/stable/) for post-quantum operations. Prefer a current wheel with ML-DSA and ML-KEM support. The basic examples use disposable keys and in-memory databases.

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

The native backend uses GCC or Clang. It links SQLite for SQL and OpenSSL **3.5 or later** for post-quantum functions. A generated executable uses system libraries and runs without Python.

```bash
titus check examples/shop.titus
titus build examples/shop.titus
./examples/shop
titusc examples/sign.titus
./examples/sign
```

See the [engine comparison](MANUAL.md#engine-coverage) for language differences. The [French guide](docs/GUIDE_FR.md) includes setup for Homebrew.

## Interactive demo

Open `site/index.html` in the downloadable project bundle or build it from the repository with Node.js 22+.

```bash
npm ci --prefix playground --ignore-scripts
npm run build --prefix playground
```

The page runs three guided scenarios in French and English. It uses Noble, Web Crypto and WebAssembly SQLite locally. Edit the values and download a runnable `.titus` program. The page is self-contained after the build. [GitHub Pages setup](docs/PUBLICATION_FR.md#3-publier-la-démo).

## Check a change

```bash
python -m pip install -e ".[dev]"
python -m unittest discover -s tests -v
python tools/canary.py --native
```

The full suite requires a native toolchain with SQLite and OpenSSL 3.5+. It includes cross-engine signatures, ciphertext, persistent keys, type checks, memory checks and SQL regression cases. [Validation notes](docs/VALIDATION.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

Copyright © 2026 Damien Demangel. [MIT license](LICENSE).
