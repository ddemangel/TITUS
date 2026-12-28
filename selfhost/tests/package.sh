#!/usr/bin/env bash
# Package the committed, tested tools for one Git revision. No local build files.
set -euo pipefail
version=0.10.0-dev
out=${1:-dist}
mkdir "$out"
sha256sum --quiet -c SHA256SUMS
for target in linux-x86_64 linux-arm64 macos-arm64 macos-x86_64 windows-x86_64; do
    name="TITUS-$version-$target"
    format=tar.gz
    [[ $target != windows-* ]] || format=zip
    git archive --format="$format" --prefix="$name/" -o "$out/$name.$format" HEAD \
        LICENSE docs/RELEASE_0.10.0-dev.md platforms/NOTICE.md platforms/licenses \
        platforms/compiler.titus "platforms/$target" examples titus/apps
    if [[ $format == zip ]]; then
        unzip -tq "$out/$name.$format"
    else
        tar -tzf "$out/$name.$format" > /dev/null
    fi
done
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
base="TITUS-$version-linux-x86_64"
tar -xzf "$out/$base.tar.gz" -C "$work"
cli="$work/$base/platforms/linux-x86_64/bin/titus"
test "$("$cli" --version)" = "TITUS $version"
PATH=/no-tools "$cli" demo shop >"$work/shop"
grep -Fxq 'line 29: HTTP 403' "$work/shop"
grep -Fxq 'line 34: HTTP 409' "$work/shop"
test "$(tail -1 "$work/shop")" = 8
(cd "$out" && sha256sum -- *.tar.gz *.zip >SHA256SUMS && sha256sum -c SHA256SUMS)
