#!/usr/bin/env bash
# First AUR submission only. Run locally after reviewing both files.
set -euo pipefail
case ${1:-} in
  prepare|publish) ;;
  *) echo 'usage: bash packaging/aur.sh prepare|publish [new-directory]' >&2; exit 1 ;;
esac
out=${2:-titus-bin}
src=$(cd "$(dirname "$0")/aur" && pwd)
remote=ssh://aur@aur.archlinux.org/titus-bin.git
mkdir "$out"
cp "$src/PKGBUILD" "$src/.SRCINFO" "$out/"
cd "$out"
if command -v makepkg >/dev/null; then
  makepkg --printsrcinfo | diff -u .SRCINFO -
fi
git init -q -b master
git add -- PKGBUILD .SRCINFO
git -c user.name='Damien Demangel' -c user.email='30856476+ddemangel@users.noreply.github.com' \
  commit -qm 'Package TITUS 0.15.1 for Arch Linux x86_64'
git remote add origin "$remote"
git ls-tree --name-only HEAD
if [[ $1 == publish ]]; then
  refs=$(git ls-remote origin)
  [[ -z $refs ]] || { echo 'AUR repository already has commits. Stop and review ownership.' >&2; exit 1; }
  git push origin HEAD:refs/heads/master
fi
