# TITUS security model

TITUS 0.7.0 is experimental. Use synthetic data and trusted programs. It has not been independently audited. No certification, complete memory-safety guarantee or protection against arbitrary code is claimed.

## Verification and incremental builds

`titus verify` executes the input and generated programs. Use trusted sources, synthetic fixtures and a trusted toolchain. Cargo may download and build dependencies. The disposable workspaces keep the example data separate. They do not restrict the operating system permissions of a process. Checks cover output and explicit assertions for the current inputs. The optional direct backend cache holds compiled runtime objects in a private local directory. Its checksum detects accidental damage. Treat the cache as trusted executable input and avoid shared writable caches.

## Shop and translated programs

The shop is a loopback exercise for one pre-registered demo buyer. It keeps amounts in cents, checks a signature over the exact payload and stores the order and stock change with one receipt. Reuse the same request ID byte for byte. An extra space creates a new ID. Keep the example offline. It has no production authentication, transport protection, payment integration or deployment configuration.

`titus convert` reads a restricted source grammar without executing it. Review generated files, build dependencies and input data before running them. Exported Python and Rust programs run under the ordinary permissions of the host process. The portable helper libraries enforce declared operations within their API. They cannot sandbox edited code or third-party dependencies. Use trusted private directories and synthetic inputs. Avoid embedding secrets in source text, which will also appear in translations.

## Direct compilation

The experimental direct generator reuses the native type checker and runtime. It emits target assembly and relies on a trusted local toolchain. The build host resolves database and key paths. Build only trusted input in a private directory and review the toolchain flags and linked libraries. The generator and its assembly instructions have no independent audit. See [validation](docs/VALIDATION.md) for tested targets.

## Compiler core and optional libraries

Treat `TITUS_NATIVE_CORE` as executable code and `TITUS_RUSTCRYPTO_LIB` as code linked into the output. Use trusted absolute paths and a private build directory. The core identifier checks version agreement only. The optional RustCrypto bridge uses foreign function calls and bundled SQLite, and supports ephemeral keys only. Its integration has no independent audit. Test key and envelope compatibility before considering any change of provider.

Compression conveys no authenticity or secrecy. Use `pack_text` for non-sensitive data. Keep secrets separate from attacker-controlled input when a compressed length could be observed. Decoding bounds one UTF-8 result at 16 MiB. Applications still need aggregate memory limits. Native `--compact` may encode string literals in reversible form. All embedded data must still be treated as visible.

## Experimental build outputs

A `.pyz` file can execute Python code. Treat it as a program and verify the source and build environment before running it. Isolation flags limit Python imports from the environment, but the process can still reach resources permitted by the operating system. Keep private input files and keys separate. Native and CPython artifacts may reveal literals and paths. Review bundled dependencies and update the embedded interpreter when distributing a standalone CLI.

The seed translator in `bootstrap/` accepts only trusted, canonical test programs. Its output is compiled as C++ with the local toolchain. Keep it separate from untrusted input. The WASI test launcher and the Windows cross target are experimental. A valid file header cannot establish runtime correctness.

A batch of JSON reads validates all declared origins before dispatch. If a network operation fails later, requests already sent can still complete. Use read-only endpoints and account for timeouts and memory consumption.

## Offline schema check

`--against` is opt-in. The caller must pass a trusted, consistent, closed SQLite backup that remains unchanged. The check compares metadata and can disclose table and column names in logs. It is not a full migration validator. SQLite [immutable mode](https://www.sqlite.org/uri.html) skips locking and change detection. Use the [backup API](https://www.sqlite.org/backup.html) for a consistent copy of a live database. Never delete [WAL files](https://www.sqlite.org/wal.html) to prepare a snapshot.

## Local receipt boundary

The `once` block assumes a trusted SQLite database, schema and process. Its receipt stores the scope, request ID and SHA-256 digest of the prepared statements and bound arguments. Use non-sensitive identifiers. The plain digest is neither encryption nor authentication. Do not rely on it to conceal low-entropy inputs. Use deterministic writes and validate the sender, entity, amount and authorization independently. Keep receipts at least as long as old requests may reappear. Restoring an older backup can make previous requests eligible for replay. A remote API, cash settlement, file, agent tool or notification cannot join this transaction. Use an outbox and a cooperating downstream consumer.

## What is enforced

- SQL value references are parsed once into SQLite placeholders and bound through the driver. Native queries also undergo in-memory schema checks. A query may still read or change every row available to the program. Apply access controls separately.
- A source needs a matching permission declaration for a database, text read or persisted key. Programs supply these declarations themselves. They make resource use visible during review. Run untrusted code only in an independently isolated environment with limited permissions and resources.
- Private handles and `secret` display as `<secret>`. This does not erase original variables, process memory, logs or source literals. Generated C, assembly and executables can contain string literals and absolute paths.
- ML-DSA-65 verifies exact message bytes with a supplied public key. Authenticate the public key separately. Add transaction identifiers, expiry and replay protection at the application layer.
- ML-KEM-768, HKDF and AES-GCM provide the mechanisms described in [the format note](docs/CRYPTO.md). The TITUS envelope is experimental. Anyone with the recipient's public key can send ciphertext. Establish sender identity separately.
- Key files use encrypted PKCS#8, a high-entropy environment secret and POSIX file restrictions. A privileged local attacker or a process with equivalent access may still recover secrets. Protect the containing directory, environment, compiler toolchain and backups.

## New local capabilities

- New outputs use exact declarations and exclusive creation. Protect the project directory against other writers. Read and database permissions retain their original directory behavior. A project may grant itself access to sensitive locations.
- Local packages are copied into a project and checked against a SHA-256 lock. Anyone who can replace both files can change the module. Inspect the source and verify its origin before installing it.
- A declared network origin can receive program data. HTTPS uses the default certificate and hostname checks. The local demo uses [Python’s development HTTP server](https://docs.python.org/3/library/http.server.html), binds only to 127.0.0.1 and has no authentication. Local processes can reach it. Use dummy data, close the process after the demo and keep it off public interfaces.
- CSV output preserves raw field content. Treat external CSV data as untrusted when importing into a spreadsheet. Sign verifies the base64 encoding of a file and Audit verifies the exact UTF-8 manifest. Keep a trusted reference to the signing public key separately. A verified digest gives no assurance that scientific conclusions are correct.
- The standalone browser editor embeds Pyodide and a separate Noble implementation. Resource limits include a worker timeout and output cap. Very large expressions can still consume memory. Use trusted demonstration data only.

## Reporting

Use the repository's **Security → Report a vulnerability** option when enabled. If unavailable, open a public issue requesting a private reporting channel with no sensitive details. Include the version and operating system only. Share any minimal synthetic reproduction through the private channel. Never send private keys, credentials, personal information or real databases.

## References

[OWASP parameterized queries](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html) · [SQLite binding](https://www.sqlite.org/c3ref/bind_blob.html) · [NIST FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) · [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final)
