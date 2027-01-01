#!/bin/sh
# Debian 13 native package. Does not publish to any repository.
set -eu
arch=$(dpkg --print-architecture)
case "$arch" in
    amd64) kit=linux-x86_64 ;;
    arm64) kit=linux-arm64 ;;
    *) echo "Unsupported architecture: $arch" >&2; exit 1 ;;
esac
test -s "lib/titus/$kit.kit"
test -s "lib/titus/$kit-small.kit"
test "$(bin/titus --version)" = "TITUS 0.15.1"
out=${1:-selfhost/build/titus_0.15.1-1_${arch}.deb}
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
base=$temp/pkg
mkdir -p "$base/DEBIAN" "$base/usr/bin" "$base/usr/lib/titus" "$base/usr/share/doc/titus"
cp bin/titus "$base/usr/bin/titus"
cp -R lib/titus/. "$base/usr/lib/titus/"
cp LICENSE "$base/usr/share/doc/titus/copyright"
cp -R licenses "$base/usr/share/doc/titus/"
cat >"$base/DEBIAN/control" <<END
Package: titus
Version: 0.15.1-1
Architecture: $arch
Maintainer: Damien Demangel <30856476+ddemangel@users.noreply.github.com>
Homepage: https://github.com/ddemangel/TITUS
Section: devel
Priority: optional
Depends: libc6 (>= 2.41)
Suggests: gcc, libllvm19, libssl-dev (>= 3.5), libsqlite3-dev, zlib1g-dev
Description: TITUS native compiler
 Compiler, command-line tools, prelinked runtimes and bundled examples.
END
chmod -R u+rwX,go+rX,go-w "$base"
dpkg-deb --root-owner-group --build "$base" "$out"
dpkg-deb -x "$out" "$temp/check"
test "$("$temp/check/usr/bin/titus" --version)" = "TITUS 0.15.1"
"$temp/check/usr/bin/titus" demo stock > "$temp/out"
cmp selfhost/tests/expected/app-stock.txt "$temp/out"
