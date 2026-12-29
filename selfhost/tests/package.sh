#!/usr/bin/env bash
# Package the committed, tested tools for one Git revision. Only the verified C bootstrap is generated.
set -euo pipefail
version=0.10.0
out=${1:-dist}
mkdir "$out"
sha256sum --quiet -c SHA256SUMS
for target in linux-x86_64 linux-arm64 macos-arm64 macos-x86_64 windows-x86_64; do
    name="TITUS-$version-$target"
    format=tar.gz
    [[ $target != windows-* ]] || format=zip
    # The quickstart Cargo project depends on selfhost/templates in the source archive.
    git archive --format="$format" --prefix="$name/" -o "$out/$name.$format" HEAD \
        LICENSE docs/RELEASE_0.10.0.md platforms/NOTICE.md platforms/licenses \
        platforms/compiler.titus "platforms/$target" examples titus/apps ':!examples/quickstart/Cargo.*'
    if [[ $format == zip ]]; then
        unzip -tq "$out/$name.$format"
    else
        tar -tzf "$out/$name.$format" > /dev/null
    fi
done
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
source_name="TITUS-$version-source"
make -s -C selfhost build/seed.c
(cd selfhost/build && sha256sum -c ../seed.sha256)
git archive --format=tar.gz --prefix="$source_name/selfhost/" --add-file=selfhost/build/seed.c \
    --prefix="$source_name/" -o "$out/$source_name.tar.gz" HEAD \
    LICENSE Makefile selfhost titus/apps titus/core titus/native examples playground/studio/data.titus
tar -xzf "$out/$source_name.tar.gz" -C "$work"
(cd "$work/$source_name/selfhost" && sha256sum -c seed.sha256)
test ! -e "$work/$source_name/platforms"
base="TITUS-$version-linux-x86_64"
tar -xzf "$out/$base.tar.gz" -C "$work"
cli="$work/$base/platforms/linux-x86_64/bin/titus"
test "$("$cli" --version)" = "TITUS $version"
PATH=/no-tools "$cli" demo shop >"$work/shop"
grep -Fxq 'line 29: HTTP 403' "$work/shop"
grep -Fxq 'line 34: HTTP 409' "$work/shop"
test "$(tail -1 "$work/shop")" = 8
(cd "$out" && sha256sum -- *.tar.gz *.zip >SHA256SUMS && sha256sum -c SHA256SUMS)
