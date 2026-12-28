#!/bin/sh
# Bundle static SQLite, OpenSSL, zlib and Zstandard. Use the system C ABI.
set -eu
: "${SQLITE_ARCHIVE:?set SQLITE_ARCHIVE to an x86-64 libsqlite3.a}"
CC=${CC:-cc}
out=${OUT:-build/packed}
mkdir -p "$out/tools" "$out/seed/bin" "$out/seed/lib/titus" "$out/linux-x86_64/bin"
base=$out/linux-x86_64
kit=$base/lib/titus
mkdir -p "$kit"
cp build/lib/titus/rt.o runtime/rt.h build/lib/titus/demo.titus "$kit/"
"$CC" -std=c11 -O2 -s -Iruntime runtime/image.c "$kit/rt.o" "$SQLITE_ARCHIVE" \
    -Wl,-z,pack-relative-relocs -Wl,-Bstatic -lcrypto -lz -lzstd -Wl,-Bdynamic -ldl -lm -lpthread -o "$out/tools/host"
"$CC" -std=c11 -O2 -s -Iruntime -DTITUS_SMALL runtime/image.c "$kit/rt.o" "$SQLITE_ARCHIVE" \
    -Wl,--gc-sections,-z,pack-relative-relocs -Wl,-Bstatic -lz -Wl,-Bdynamic -ldl -lm -pthread -o "$out/tools/small"
build/mkkit "$out/tools/small" "$kit/linux-x86_64-small.kit"
build/mkkit "$out/tools/host" "$kit/linux-x86_64.kit"
cp "$kit/linux-x86_64.kit" "$out/seed/lib/titus/"
cp build/bin/titus "$out/seed/bin/titus"
sh tests/assets.sh "$kit"
mkdir -p "$kit/ports"
cp templates/* "$kit/ports/"
rm -f "$base/bin/titus" "$out/tools/again"
PATH=/no-tools "$out/seed/bin/titus" self build/compiler.titus --target linux-x86_64 -o "$base/bin/titus"
PATH=/no-tools "$base/bin/titus" self build/compiler.titus --target linux-x86_64 -o "$out/tools/again"
cmp "$base/bin/titus" "$out/tools/again"
PATH=/no-tools "$base/bin/titus" demo > "$out/tools/receipt"
cmp "$out/tools/receipt" ../examples/quickstart/04_orders_with_signature.txt
echo 'Packed x86-64 self-build and replay passed'
