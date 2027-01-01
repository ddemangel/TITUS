#!/bin/bash
# Derive installer metadata only after the final platform archives exist.
set -euo pipefail
version=0.15.1
cd "${1:-dist}"
base="https://github.com/ddemangel/TITUS/releases/download/v$version"
stem="TITUS-$version"
digest() {
    sha256sum "$stem-$1" | cut -d' ' -f1
}
arm=$(digest macos-arm64.tar.gz)
intel=$(digest macos-x86_64.tar.gz)
win=$(digest windows-x86_64.zip)
linux=$(digest linux-x86_64.tar.gz)

cat > titus.rb <<EOF
class Titus < Formula
  desc "Native compiler for TITUS with SQLite and signed messages"
  homepage "https://github.com/ddemangel/TITUS"
  version "$version"
  license "MIT"

  if Hardware::CPU.arm?
    url "$base/$stem-macos-arm64.tar.gz"
    sha256 "$arm"
  else
    url "$base/$stem-macos-x86_64.tar.gz"
    sha256 "$intel"
  end

  depends_on :macos

  def install
    libexec.install "bin", "lib", "licenses", "LICENSE"
    bin.install_symlink libexec/"bin/titus"
  end

  test do
    assert_equal "TITUS #{version}", shell_output("#{bin}/titus --version").strip
    (testpath/"basket.titus").write "print dot([2, 1], [650, 180])\n"
    system bin/"titus", "build", "basket.titus", "-o", "basket"
    assert_equal "1480", shell_output("./basket").strip
  end
end
EOF

cat > titus.json <<EOF
{
    "version": "$version",
    "description": "Native TITUS compiler with SQLite and signed messages",
    "homepage": "https://github.com/ddemangel/TITUS",
    "license": "MIT",
    "architecture": {
        "64bit": {
            "url": "$base/$stem-windows-x86_64.zip",
            "hash": "$win",
            "extract_dir": "$stem-windows-x86_64"
        }
    },
    "bin": "bin\\\\titus.exe"
}
EOF

cat > PKGBUILD <<EOF
pkgname=titus-bin
pkgver=$version
pkgrel=1
pkgdesc='Native TITUS compiler with SQLite and signed messages'
arch=('x86_64')
url='https://github.com/ddemangel/TITUS'
license=('MIT')
depends=('glibc>=2.41')
optdepends=('llvm-libs: optional LLVM 19 backend with libLLVM.so.19.1')
provides=("titus=\$pkgver")
conflicts=('titus')
options=('!strip' '!debug')
source=("\$url/releases/download/v\$pkgver/TITUS-\$pkgver-linux-x86_64.tar.gz")
sha256sums=('$linux')

package() {
    cd "TITUS-\$pkgver-linux-x86_64"
    install -Dm755 bin/titus "\$pkgdir/usr/bin/titus"
    install -d "\$pkgdir/usr/lib"
    cp -R lib/titus "\$pkgdir/usr/lib/"
    install -Dm644 LICENSE "\$pkgdir/usr/share/licenses/\$pkgname/LICENSE"
    cp -R licenses "\$pkgdir/usr/share/licenses/\$pkgname/"
}
EOF
