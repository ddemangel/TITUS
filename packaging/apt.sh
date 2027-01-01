#!/usr/bin/env bash
# Maintainer command. Sign only the reviewed release. Nothing secret goes in Git.
set -euo pipefail
export LC_ALL=C
umask 022
fail() { echo "$*" >&2; exit 1; }
mode=${1:-}
case "$mode" in
  test|prepare|publish) ;;
  *) fail "usage: bash packaging/apt.sh test|prepare|publish [new-directory]" ;;
esac
out=${2:-titus-apt}
debs=
expected=EC66A6D20161EA4E1889FB9C48335D47D836FA83
version=0.15.1
remote=https://github.com/ddemangel/TITUS.git
uri=https://raw.githubusercontent.com/ddemangel/TITUS/apt
release=https://github.com/ddemangel/TITUS/releases/download/v$version
# Compare against hashes reviewed with the recipe, independently of the download.
amd64=cfbd7e834cf36ff1af289bf8fbcfdeeaf45083172f0cd5d47892ff1628c45adb
arm64=ec7bdcdbf6936a170e962c0f0b20fa91ee4656beeb16678a4776d14e2c1e36f3
for cmd in ar curl gpg tar gzip git; do command -v "$cmd" >/dev/null || fail "Missing $cmd"; done
sha() {
  if command -v sha256sum >/dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1
}
size() { wc -c <"$1" | tr -d ' '; }
tmp=$(mktemp -d)
cleanup() {
  if [[ $mode == test ]]; then gpgconf --homedir "$tmp/key" --kill gpg-agent >/dev/null 2>&1 || true; fi
  rm -rf "$tmp"
}
trap cleanup EXIT
mkdir "$out"
out=$(cd "$out" && pwd)
if [[ $mode == test && -n ${TITUS_TEST_DEBS:-} ]]; then
  debs=$(cd "$TITUS_TEST_DEBS" && pwd)
fi
cd "$out"
repo_git() {
  if command -v gh >/dev/null && gh auth status --hostname github.com >/dev/null 2>&1; then
    git -c 'credential.https://github.com.helper=!gh auth git-credential' "$@"
  else
    git "$@"
  fi
}
if [[ $mode == publish ]]; then
  git init -q -b apt
  git remote add origin "$remote"
  before=$(repo_git ls-remote --heads origin refs/heads/apt)
  if [[ -n $before ]]; then
    repo_git fetch -q --depth=1 origin refs/heads/apt
    git update-ref refs/heads/apt FETCH_HEAD
    git show HEAD:titus-archive-keyring.asc >"$tmp/previous.asc"
    git show HEAD:dists/trixie/Release >"$tmp/previous.release"
    if git cat-file -e HEAD:pool; then git restore --source=HEAD --staged -- pool; fi
  fi
fi
mkdir pool
for arch in amd64 arm64; do
  file="titus_${version}-1_${arch}.deb"
  if [[ -n ${debs:-} ]]; then
    cp "$debs/$file" "pool/$file"
  else
    curl -fsSL --retry 3 --proto '=https' --proto-redir '=https' "$release/$file" -o "pool/$file"
  fi
  hash=$(sha "pool/$file")
  [[ $hash == "${!arch}" ]] || fail "Unexpected SHA-256 for $file"
  index="dists/trixie/main/binary-$arch"
  mkdir -p "$index"
  ar p "pool/$file" control.tar.xz | tar -xJOf - ./control >"$index/Packages"
  for field in "Package: titus" "Version: $version-1" "Architecture: $arch"; do
    grep -Fx "$field" "$index/Packages" >/dev/null || fail "Wrong control fields"
  done
  printf 'Filename: pool/%s\nSize: %s\nSHA256: %s\n\n' "$file" "$(size "pool/$file")" "$hash" >>"$index/Packages"
  gzip -n -c "$index/Packages" >"$index/Packages.gz"
done
if [[ $mode == test ]]; then
  export GNUPGHOME="$tmp/key"
  mkdir -m 700 "$GNUPGHOME"
  # Match the archive's certifying primary key and separate signing subkey.
  temporary=(gpg --batch --pinentry-mode loopback --passphrase '')
  "${temporary[@]}" --quick-generate-key 'TITUS disposable test key' ed25519 cert 1d
  primary=$(gpg --batch --with-colons --list-secret-keys | awk -F: '$1=="fpr"{print $10}')
  "${temporary[@]}" --quick-add-key "$primary" ed25519 sign 1d
  # Leave a full timestamp interval after GnuPG creates the binding signature.
  sleep 2
else
  export GNUPGHOME="$HOME/.gnupg-titus-apt"
  [[ -d $GNUPGHOME ]] || fail "Restore the dedicated signing key to $GNUPGHOME first"
fi
fingerprint=$(gpg --batch --with-colons --list-secret-keys | awk -F: '$1=="sec"{main=1} $1=="fpr" && main {print $10; main=0}')
[[ $fingerprint =~ ^[0-9A-F]{40}$ ]] || fail "Expected one dedicated signing key in $GNUPGHOME"
if [[ $mode == test ]]; then
  gpg --batch --armor --export-options export-minimal --export "$fingerprint" >titus-archive-keyring.asc
else
  [[ $fingerprint == "$expected" ]] || fail "Wrong archive signing key"
  # Preserve the original public certificate byte for byte, including its armor.
  curl -fsSL --retry 3 --proto '=https' --proto-redir '=https' "$uri/titus-archive-keyring.asc" -o titus-archive-keyring.asc
  [[ $(sha titus-archive-keyring.asc) == b52dc9ab2a6297bf955d2478ef6d62d2efff73de70313070ff0fd03234d90533 ]] || fail "Archive certificate changed"
fi
if [[ -f $tmp/previous.asc ]]; then
  cmp "$tmp/previous.asc" titus-archive-keyring.asc
  previous=$(awk '/^Version: /{print $2}' "$tmp/previous.release")
  awk -v a="$previous" -v b="$version" 'BEGIN{
    if (split(a,x,".")!=3 || split(b,y,".")!=3) exit 1
    for (i=1;i<=3;i++) if (x[i]+0!=y[i]+0) exit (x[i]+0>y[i]+0)
  }' || fail 'Refusing a downgrade'
fi
(
  cd dists/trixie
  valid=$(date -u -d '+180 days' -R 2>/dev/null || date -u -v+180d '+%a, %d %b %Y %T +0000')
  {
    echo 'Origin: TITUS'
    echo 'Label: TITUS'
    echo 'Suite: trixie'
    echo 'Codename: trixie'
    echo "Version: $version"
    echo 'Architectures: amd64 arm64'
    echo 'Components: main'
    echo 'NotAutomatic: yes'
    echo 'ButAutomaticUpgrades: yes'
    echo "Date: $(date -u '+%a, %d %b %Y %T +0000')"
    echo "Valid-Until: $valid"
    echo 'SHA256:'
    for f in main/binary-*/Packages{,.gz}; do
      printf ' %s %s %s\n' "$(sha "$f")" "$(size "$f")" "$f"
    done
  } >Release
  gpg --local-user "$fingerprint" --digest-algo SHA256 --clearsign --output InRelease Release
  gpg --local-user "$fingerprint" --digest-algo SHA256 --armor --detach-sign --output Release.gpg Release
  gpg --verify InRelease
  gpg --verify Release.gpg Release
)
{
  echo 'Types: deb'
  echo "URIs: $uri"
  echo 'Suites: trixie'
  echo 'Components: main'
  echo 'Signed-By:'
  sed -e 's/^$/./' -e 's/^/ /' titus-archive-keyring.asc
} >titus.sources
echo "Fingerprint $fingerprint"
echo "titus.sources SHA-256 $(sha titus.sources)"
if [[ $mode == publish ]]; then
  [[ $(sha titus.sources) == 5deffeb4609700a2ba45dc573caf1aef75736385b877c665f06567b38dca82c2 ]] || fail "Client configuration changed"
  git add -- dists pool/*.deb titus-archive-keyring.asc titus.sources
  git -c user.name='TITUS release' -c user.email='30856476+ddemangel@users.noreply.github.com' \
    commit -qm "Sign TITUS $version for Debian 13"
  repo_git push origin HEAD:refs/heads/apt
  echo "Published $uri/titus.sources"
fi
