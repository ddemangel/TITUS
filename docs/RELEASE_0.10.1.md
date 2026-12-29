# TITUS 0.10.1 · Native runtime update

This patch replaces a pointer to a local recovery buffer with a thread-local jump environment. The active call owns recovery. Tests exercise repeated failures followed by successful allocations, transaction rollback and parallel work. Both the CLI and the runtime images have been rebuilt. Upgrade the entire platform directory and rebuild your native applications to pick up the runtime change.

## Try a shop

Extract the archive for your system. Keep the matching `bin` and `lib` directories together. Run the command from the top of the extracted archive.

| Platform | First command |
| --- | --- |
| Linux x86-64, glibc 2.38+ | `./platforms/linux-x86_64/bin/titus demo shop` |
| Linux ARM64, Debian 13 | `./platforms/linux-arm64/bin/titus demo shop` |
| macOS Apple Silicon | `./platforms/macos-arm64/bin/titus demo stock` |
| macOS Intel | `./platforms/macos-x86_64/bin/titus demo stock` |
| Windows x64, PowerShell | `.\platforms\windows-x86_64\bin\titus.exe demo stock` |

On Linux the same order arrives three times. One sale leaves eight notebooks. The client also checks the responses to an altered message and a conflicting order. On desktop previews, try the local stock reservation.

## Native tools and optional exports

The five native archives contain the TITUS compiler, runtime images and TITUS examples. Source conversion works out of the box. To create a Python or Rust project with `--project`, copy the `selfhost/templates` directory from `TITUS-0.10.1-source.tar.gz` to `platforms/<target>/lib/titus/ports`. The source archive includes the verified C bootstrap for a clean Linux build without a previous TITUS installation.

**Experimental.** The desktop previews use in-memory SQLite and omit the Linux cryptographic operations. The macOS binaries are not notarized. HTTP is local only. Use disposable data. Check `platforms/NOTICE.md` and compare the checksum of your download with `SHA256SUMS`.

[Guide en français](https://github.com/ddemangel/TITUS/blob/v0.10.1/docs/GUIDE_FR.md) · [Manual](https://github.com/ddemangel/TITUS/blob/v0.10.1/MANUAL.md) · [Previous release](https://github.com/ddemangel/TITUS/releases/tag/v0.10.0)
