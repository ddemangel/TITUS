#!/usr/bin/env bash
# Run from a clean checkout after the five native CI jobs and offline browser tests.
set -euo pipefail
stem=TITUS-0.15.1
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
out=$PWD/dist
mkdir "$out"
export LC_ALL=C
source_dir="$tmp/$stem-source"
mkdir "$source_dir"
git archive HEAD | tar -xf - -C "$source_dir"
(
  cd "$source_dir/selfhost"
  sh prepare-seed.sh
  mv build/seed.c seed.c
  rmdir build
  rm seed.c.in
  sha256sum -c seed.sha256
)
test "$(openssl dgst -sha3-256 -r vendor/sqlite3.c | cut -d' ' -f1)" = 0ec0baba5c3f7d2a1b50193495f90d4336bf218d7d10ee29af0c7dedf16d3156
cp vendor/sqlite3.c "$source_dir/vendor/"
cp site/index.html "$source_dir/TITUS-Demo.html"
cp site/shop.html "$source_dir/TITUS-Boutique.html"
cp docs/index.html "$source_dir/TITUS-Guide-FR.html"
for dir in source linux-x86_64 linux-arm64 macos-arm64 macos-x86_64 windows-x86_64; do
  name="$stem-$dir"
  root="$tmp/$name"
  if [[ $dir != source ]]; then
    cp -a "platforms/$dir" "$root"
    for entry in LICENSE README.md SECURITY.md docs editors examples bench deploy packaging selfhost titus licenses playground vendor TITUS-Demo.html TITUS-Boutique.html TITUS-Guide-FR.html; do
      if [[ $entry == vendor ]]; then
        mkdir "$root/vendor"
        cp "$source_dir"/vendor/{README.md,get.sh} "$root/vendor/"
      else
        cp -a "$source_dir/$entry" "$root/"
      fi
    done
    cp "$source_dir/Makefile" "$root/"
    exe=bin/titus
    if [[ $dir == windows-* ]]; then exe=bin/titus.exe; fi
    test -s "$root/$exe"
    test -s "$root/lib/titus/$dir.kit"
    test -s "$root/lib/titus/$dir-small.kit"
    test -s "$root/lib/titus/rt.o"
    cmp "$root/lib/titus/spec.json" "$source_dir/selfhost/spec.json"
  fi
  if find "$root" -type f \( -iname '*.py' -o -iname '*.pyc' -o -iname '*.rs' -o -iname 'cargo.*' -o -iname '*.pem' -o -iname '*.key' -o -iname '*.db' \) | grep .; then exit 1; fi
  if [[ $dir == windows-* ]]; then
    (cd "$tmp" && zip -q -r "$out/$name.zip" "$name")
    unzip -tq "$out/$name.zip"
  else
    tar -C "$tmp" --sort=name --owner=0 --group=0 --numeric-owner --mtime="@$(git log -1 --format=%ct)" -czf "$out/$name.tar.gz" "$name"
    tar -tzf "$out/$name.tar.gz" >/dev/null
  fi
done
# The stand-alone .deb files must be identical to those in the portable kits.
cp platforms/linux-x86_64/installers/titus_0.15.1-1_amd64.deb "$out/"
cp platforms/linux-arm64/installers/titus_0.15.1-1_arm64.deb "$out/"
bash packaging/managers.sh "$out"
cd "$out"
sha256sum *.deb > SHA256SUMS-deb
sha256sum *.tar.gz *.zip *.deb titus.rb titus.json PKGBUILD > SHA256SUMS
sha256sum -c SHA256SUMS
test "$(wc -l <SHA256SUMS)" -eq 11
