# TITUS 0.10.0 · Native release

One signed order, three deliveries, one stock change. On Linux, run the local shop to see a valid retry, a rejected signature and a conflicting order. No Python or Rust installation is needed for the native tools.

Unpack the binary archive for your system and open a terminal in its top directory. Keep both `bin` and `lib`. Check that `--version` prints `TITUS 0.10.0`. The [0.7 sources](https://github.com/ddemangel/TITUS/tree/v0.7.0) remain available for projects that need the historical toolchain.

| Archive | First command |
| --- | --- |
| Linux x86-64, glibc 2.38+ | `./platforms/linux-x86_64/bin/titus demo shop` |
| Linux ARM64, Debian 13 with zlib and Zstandard | `./platforms/linux-arm64/bin/titus demo shop` |
| macOS Apple Silicon | `./platforms/macos-arm64/bin/titus demo stock` |
| macOS Intel | `./platforms/macos-x86_64/bin/titus demo stock` |
| Windows x64, PowerShell | `.\platforms\windows-x86_64\bin\titus.exe demo stock` |

**Building from source on Linux?** Choose `TITUS-0.10.0-source.tar.gz` for the TITUS sources, runtime and checked C bootstrap with no precompiled TITUS executable. From its root, run `make isolated` with the [build dependencies](https://github.com/ddemangel/TITUS/blob/v0.10.0/selfhost/README.md). Check the package hashes against `SHA256SUMS`.

The compiler, type checker, interpreter and converter are written in TITUS and use a C runtime. Linux adds direct x86-64 and ARM64 builds, batch operations, seven demos and structured diagnostics. On Debian 13 x86-64, the same batch program processed 10,000 orders in 5.456 s with four workers and 16.908 s with one (medians of three trials). The earlier preview showed a slowdown in single-threaded cryptography compared to 0.9-dev. [Workloads and measurements](https://github.com/ddemangel/TITUS/tree/v0.10.0/benchmarks).

**Experimental.** The desktop previews support in-memory SQLite and omit the Linux cryptographic operations. macOS packages are not notarized. See `platforms/NOTICE.md` before use. Local HTTP only. Use disposable data. No independent security audit or complete 0.7 compatibility claim.

[Source and setup](https://github.com/ddemangel/TITUS/tree/v0.10.0) · [Migration](https://github.com/ddemangel/TITUS/blob/v0.10.0/MANUAL.md) · [Previous release](https://github.com/ddemangel/TITUS/releases/tag/v0.7.0)
