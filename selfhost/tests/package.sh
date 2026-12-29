#!/usr/bin/env bash
# Package the committed, tested tools for one Git revision. Only the verified C bootstrap is generated.
set -euo pipefail
version=0.10.1
out=${1:-dist}
mkdir "$out"
sha256sum --quiet -c SHA256SUMS
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
for target in linux-x86_64 linux-arm64 macos-arm64 macos-x86_64 windows-x86_64; do
    name="TITUS-$version-$target"
    format=tar.gz
    [[ $target != windows-* ]] || format=zip
    # Keep the optional export projects and conversion fixtures in the source archive.
    git archive --format="$format" --prefix="$name/" -o "$out/$name.$format" HEAD \
        LICENSE "docs/RELEASE_$version.md" platforms/NOTICE.md platforms/licenses \
        platforms/compiler.titus "platforms/$target" examples titus/apps \
        ":!platforms/$target/lib/titus/ports" ':!examples/quickstart/Cargo.*' \
        ':!examples/quickstart/*.py' ':!examples/quickstart/*.rs'
    if [[ $format == zip ]]; then
        unzip -tq "$out/$name.$format"
        unzip -Z1 "$out/$name.$format" >"$work/files"
    else
        tar -tzf "$out/$name.$format" >"$work/files"
    fi
    if grep -E '(/ports/|/Cargo[.](lock|toml)$|[.](py|rs)$)' "$work/files"; then
        echo "Export support found in native archive $name" >&2
        exit 1
    fi
    grep -Fxq "$name/examples/quickstart/03_simple_shop.titus" "$work/files"
done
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
order="$work/$base/examples/quickstart/04_orders_with_signature.titus"
PATH=/no-tools "$cli" run "$order" | cmp - selfhost/tests/expected/04_orders_with_signature.txt
PATH=/no-tools "$cli" convert "$order" --to python -o "$work/plain.py"
PATH=/no-tools "$cli" convert "$work/plain.py" --to rust -o "$work/plain.rs"
PATH=/no-tools "$cli" convert "$work/plain.rs" --to titus -o "$work/plain.titus"
PATH=/no-tools "$cli" run "$work/plain.titus" | cmp - selfhost/tests/expected/04_orders_with_signature.txt
if "$cli" convert "$order" --to python --project "$work/absent" 2>"$work/error"; then exit 1; fi
grep -Fq 'missing export support' "$work/error"
test ! -e "$work/absent"
cp -R "$work/$source_name/selfhost/templates" "$work/$base/platforms/linux-x86_64/lib/titus/ports"
for lang in python rust; do
    PATH=/no-tools "$cli" convert "$order" --to "$lang" --project "$work/$lang"
done
test -s "$work/python/main.py"
test -s "$work/rust/src/main.rs"
(cd "$out" && sha256sum -- *.tar.gz *.zip >SHA256SUMS && sha256sum -c SHA256SUMS)
