# TITUS 0.10.1 security model

This native release is experimental and has no independent security audit. Use trusted code, test data and disposable keys. Run untrusted workloads outside your normal account and protect the process with operating system controls.

## Scope of the checks

- The compiler checks declared capabilities. SQL values use bound parameters. Permissions are application rules and cannot isolate a process from the operating system.
- Treat the native executables, runtime images, seed and build toolchain as trusted code. Use matching files from one release. SHA-256 checksums detect changed bytes when compared with a trusted reference. Use the privileged `self` mode only with the reviewed compiler source.
- On Linux, signing and encryption use OpenSSL through the C runtime. Keep private directories and key passwords out of source control. The desktop previews omit the Linux key operations. See [platform differences](platforms/NOTICE.md).
- HTTP demos only use loopback with temporary keys. They have no production transport security, payment integration or authentication service. Reuse an identical request ID and payload on retry. A cancelled client read may follow a committed server write.
- Conversions cover a restricted subset. Inspect generated projects, dependencies and permissions before execution. Separate the [0.7 security model](https://github.com/ddemangel/TITUS/blob/v0.7.0/SECURITY.md) from the current native implementation.

## Reporting

Use the repository's **Security → Report a vulnerability** option when enabled. If unavailable, open a public issue requesting a private reporting channel with no sensitive details. Include the version and operating system only. Share any minimal synthetic reproduction through the private channel. Never send private keys, credentials, personal information or real databases.

## References

[OWASP parameterized queries](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html) · [SQLite binding](https://www.sqlite.org/c3ref/bind_blob.html) · [NIST FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) · [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final)
