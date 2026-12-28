# TITUS 0.10.0-dev · Native preview

One signed order, three deliveries, one stock change. On Linux, run the local shop to see a valid retry, a rejected signature and a conflicting order. No Python or Rust installation is needed for the native tools.

Unpack the archive for your system and open a terminal in its top directory. Keep both `bin` and `lib`. Use the full source checkout for the tests and the legacy 0.7 toolchain.

| Archive | First command |
| --- | --- |
| Linux x86-64, glibc 2.38+ | `./platforms/linux-x86_64/bin/titus demo shop` |
| Linux ARM64, Debian 13 with zlib and Zstandard | `./platforms/linux-arm64/bin/titus demo shop` |
| macOS Apple Silicon | `./platforms/macos-arm64/bin/titus demo stock` |
| macOS Intel | `./platforms/macos-x86_64/bin/titus demo stock` |
| Windows x64, PowerShell | `.\platforms\windows-x86_64\bin\titus.exe demo stock` |

The compiler, type checker, interpreter and converter are written in TITUS and use a C runtime. Linux adds direct x86-64 and ARM64 builds, batch operations, seven demos and structured diagnostics. In one Linux run, four workers processed 10,000 orders in 5.739 s versus 16.748 s with one worker using the same batch code. Single-threaded cryptography took longer than in the 0.9 development build. [Workloads and measurements](https://github.com/ddemangel/TITUS/tree/v0.10.0-dev/benchmarks).

**Experimental.** The desktop previews support in-memory SQLite and omit the Linux cryptographic operations. macOS packages are not notarized. See `platforms/NOTICE.md` before use. Local HTTP only. Use disposable data. No independent security audit or complete 0.7 compatibility claim.

[Source and setup](https://github.com/ddemangel/TITUS/tree/v0.10.0-dev) · [Migration](https://github.com/ddemangel/TITUS/blob/v0.10.0-dev/MANUAL.md) · [Previous release](https://github.com/ddemangel/TITUS/releases/tag/v0.7.0)
