#!/bin/sh
# SYSROOT contains the target Debian 13 headers and ARM64 libraries.
# Build the host tool first with make verify.
set -eu
: "${SYSROOT:?set SYSROOT to the ARM64 sysroot}"
ZIG=${ZIG:-zig}
QEMU=${QEMU:-qemu-aarch64}
out=${OUT:-build/cross}
dest=$out/linux-arm64
mkdir -p "$out/tools" "$out/includes" "$dest/bin" "$dest/lib/titus"
cp "${ZLIB_INCLUDE:-/usr/include}/zconf.h" "${ZLIB_INCLUDE:-/usr/include}/zlib.h" "$out/includes/"
lib=$SYSROOT/usr/lib/aarch64-linux-gnu
cross(){
    "$ZIG" cc -target aarch64-linux-gnu.2.41 -I"$out/includes" \
        -isystem "$SYSROOT/usr/include/aarch64-linux-gnu" -isystem "$SYSROOT/usr/include" \
        -Iruntime -I../titus/native -O2 -std=c11 "$@"
}
kit=$dest/lib/titus
cross -g0 -ffunction-sections -fdata-sections -c runtime/rt.c -o "$kit/rt.o"
cross runtime/image.c "$kit/rt.o" "$lib/libsqlite3.a" "$lib/libcrypto.a" \
    "$lib/libz.so.1" "$lib/libzstd.so.1" -lm -pthread -ldl -s -o "$out/tools/arm-host"
cross -DTITUS_SMALL -Wl,--gc-sections runtime/image.c "$kit/rt.o" "$lib/libsqlite3.a" \
    "$lib/libz.so.1" -lm -pthread -ldl -s -o "$out/tools/arm-small"
build/mkkit "$out/tools/arm-small" "$kit/linux-arm64-small.kit"
build/mkkit "$out/tools/arm-host" "$kit/linux-arm64.kit"
cp "$kit/linux-arm64.kit" build/lib/titus/
cp runtime/rt.h ../examples/quickstart/04_orders_with_signature.titus "$kit/"
mv "$kit/04_orders_with_signature.titus" "$kit/demo.titus"
sh tests/assets.sh "$kit"
mkdir -p "$kit/ports"
cp templates/* "$kit/ports/"
rm -f "$dest/bin/titus" "$out/tools/again"
build/bin/titus self build/compiler.titus --target linux-arm64 -o "$dest/bin/titus"
armrun(){
    "$QEMU" -L "$SYSROOT" -E LD_LIBRARY_PATH=/usr/lib/aarch64-linux-gnu -E PATH=/no-tools "$@"
}
armrun "$dest/bin/titus" self build/compiler.titus --target linux-arm64 -o "$out/tools/again"
cmp "$dest/bin/titus" "$out/tools/again"
armrun "$dest/bin/titus" demo > "$out/tools/receipt"
cmp "$out/tools/receipt" ../examples/quickstart/04_orders_with_signature.txt
echo 'ARM64 self-build and replay passed'
