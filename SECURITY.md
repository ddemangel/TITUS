# TITUS security model

TITUS 0.2 is experimental. Use synthetic data and trusted programs. It has not been independently audited. No certification, complete memory-safety guarantee or protection against arbitrary code is claimed.

## What is enforced

- SQL value references are parsed once into SQLite placeholders and bound through the driver. Native queries also undergo in-memory schema checks. A query may still read or change every row available to the program. Apply access controls separately.
- A source needs a matching permission declaration for a database, text read or persisted key. Programs supply these declarations themselves. They make resource use visible during review. Run untrusted code only in an independently isolated environment with limited permissions and resources.
- Private handles and `secret` display as `<secret>`. This does not erase original variables, process memory, logs or source literals. Generated C and executables can contain string literals and absolute paths.
- ML-DSA-65 verifies exact message bytes with a supplied public key. Authenticate the public key separately. Add transaction identifiers, expiry and replay protection at the application layer.
- ML-KEM-768, HKDF and AES-GCM provide the mechanisms described in [the format note](docs/CRYPTO.md). The TITUS envelope is experimental. Anyone with the recipient's public key can send ciphertext. Establish sender identity separately.
- Key files use encrypted PKCS#8, a high-entropy environment secret and POSIX file restrictions. A privileged local attacker or a process with equivalent access may still recover secrets. Protect the containing directory, environment, compiler toolchain and backups.

## Reporting

Use the repository's **Security → Report a vulnerability** option when enabled. If unavailable, open a public issue requesting a private reporting channel with no sensitive details. Include the version and operating system only. Share any minimal synthetic reproduction through the private channel. Never send private keys, credentials, personal information or real databases.

## References

[OWASP parameterized queries](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html) · [SQLite binding](https://www.sqlite.org/c3ref/bind_blob.html) · [NIST FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) · [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final)
