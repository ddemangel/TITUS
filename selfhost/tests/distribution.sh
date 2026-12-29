#!/bin/sh
# From the extracted root on Linux x86-64. Optional SYSROOT and QEMU run ARM64.
set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
base=$PWD
cli="$base/platforms/linux-x86_64/bin/titus"
src="$base/platforms/compiler.titus"
cat titus/core/parse.titus >"$d/assembled"
for part in scan types library expr sql flow check emit vm convert import machine demo main;do
    cat "selfhost/src/$part.titus" >>"$d/assembled"
done
cmp "$src" "$d/assembled"
PATH=/no-tools "$cli" self "$src" -o "$d/seed.c"
cp selfhost/seed.sha256 "$d/"
(cd "$d" && sha256sum --quiet -c seed.sha256)
for arch in linux-x86_64 linux-arm64;do
    PATH=/no-tools "$cli" self "$src" --target "$arch" -o "$d/$arch"
    cmp "platforms/$arch/bin/titus" "$d/$arch"
    echo "Identical self-build $arch"
done
PATH=/no-tools "$cli" demo >"$d/summary"
cmp "$d/summary" examples/quickstart/04_orders_with_signature.txt
for arch in linux-x86_64 linux-arm64 macos-arm64 macos-x86_64 windows-x86_64;do
    PATH=/no-tools "$cli" build titus/apps/stock/main.titus --target "$arch" -o "$d/demo-$arch"
    file -b "$d/demo-$arch" | cut -c1-95
done
PATH=/no-tools "$d/demo-linux-x86_64" >"$d/shop"
cmp "$d/shop" selfhost/tests/expected/app-stock.txt
if test -n "${QEMU:-}" && test -n "${SYSROOT:-}";then
    armrun(){
        "$QEMU" -L "$SYSROOT" -E LD_LIBRARY_PATH=/usr/lib/aarch64-linux-gnu -E PATH=/no-tools "$@"
    }
    armrun "$d/demo-linux-arm64" >"$d/stock"
    cmp "$d/stock" "$d/shop"
    armrun "$base/platforms/linux-arm64/bin/titus" self "$src" --target linux-arm64 -o "$d/second-arm"
    cmp "$d/second-arm" platforms/linux-arm64/bin/titus
    echo "ARM64 execution and identical rebuild under QEMU"
fi
TITUS_TEST_CLI="$cli" sh selfhost/tests/native.sh
