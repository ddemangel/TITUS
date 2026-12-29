# TITUS 0.10 native manual

[Quick start](README.md) · [French guide](docs/GUIDE_FR.md) · [0.7 manual](https://github.com/ddemangel/TITUS/blob/v0.7.0/MANUAL.md)

## Migrating from 0.7

Keep your old compiler and data. Unpack 0.10 into a fresh directory, keeping each `bin` next to its own `lib`. The runtime image format changed. Rebuild applications from trusted source and compare results on copies of your inputs. Do not mix compiler versions or their `.kit` files.

| Need | Native 0.10 | Boundary |
| --- | --- | --- |
| Check source | `titus check file.titus --json` | First diagnostic only. A successful check does not exercise runtime data or permissions. |
| Interpret | `titus run file.titus` | For editor input use `titus check --json -`. For modules check the actual file so relative paths resolve. |
| Compile | `titus build file.titus -o app` | Direct by default in the supplied packages. The direct image reserves 2 MiB for code and literals. |
| Cross-compile | `titus build file.titus --target linux-arm64 -o app-arm` | Linux x86-64 includes all five kits. Other packages include their own. Desktop capabilities are reduced. |
| Generate C | `titus emit file.titus -o app.c` | Linux also offers `--target c11` with a C toolchain and development libraries. |
| Convert | `titus convert file.titus --to python --project output` | File conversion is built in. For Python or Rust `--project` in a native download, copy `selfhost/templates` from the matching source archive to `platforms/<target>/lib/titus/ports`. TITUS, Python and Rust share a restricted subset. External libraries and arbitrary projects require manual porting. |
| Parallel work | `titus parallel -j 2 first.titus second.titus` | POSIX, read-only inputs and separate in-memory databases. Linux also supports ordered cryptographic batches. |
| Legacy tools | [Run 0.7 separately](https://github.com/ddemangel/TITUS/blob/v0.7.0/README.md) | Use the historical package for `verify`, `--against`, bytecode, WASI, Studio and unsupported dynamic programs. |

## Build and run

From a Linux x86-64 source checkout, use a fresh output directory.

```sh
export PATH="$PWD/platforms/linux-x86_64/bin:$PATH"
mkdir -p build
titus check examples/quickstart/04_orders_with_signature.titus --json
titus run examples/quickstart/04_orders_with_signature.titus
titus build examples/quickstart/04_orders_with_signature.titus -o build/orders
./build/orders > build/orders.txt
cmp build/orders.txt examples/quickstart/04_orders_with_signature.txt
```

For file signing, see the [signing application](titus/apps/sign/). Generate disposable keys and keep private directories separate from the checkout. The [shop](titus/apps/shop/) uses a private loopback server and a bounded demo session. The [guard example](selfhost/tests/guard.titus) exercises rollback and retry after a failed write.

## Differences to test before switching

- HTTP only accepts `http://127.0.0.1:PORT` on POSIX. Declare the origin with `allow network` or `allow listen`. Cancelling a response does not reverse a request.
- Supported `try` and `catch` cases include selected data, index, arithmetic and transaction errors. Recovery across arbitrary function calls is incomplete.
- Without a locally declared schema, simple reads from an existing database can return numbers as text. Use `number(row.quantity)` before arithmetic or redeclare the table with `CREATE TABLE IF NOT EXISTS`.
- SQLite on the desktop previews is in memory only. Use Linux for signing, encryption, key operations and the full set of demos. Windows also omits zlib, POSIX modules and parallel jobs.
- A native compiler rebuild from source still needs C and development libraries. The [bootstrap guide](selfhost/README.md) explains how to check the generated seed and three successive native builds.

See [tested coverage](VERIFICATION-0.10.md), [target libraries](platforms/NOTICE.md) and [security](SECURITY.md).
