class Titus < Formula
  desc "Native compiler for TITUS with SQLite and signed messages"
  homepage "https://github.com/ddemangel/TITUS"
  version "0.15.1"
  license "MIT"

  if Hardware::CPU.arm?
    url "https://github.com/ddemangel/TITUS/releases/download/v0.15.1/TITUS-0.15.1-macos-arm64.tar.gz"
    sha256 "7c9c0a847a8465c552953bc1520c9b7624237548e6ef668238b7f3d8995fdc59"
  else
    url "https://github.com/ddemangel/TITUS/releases/download/v0.15.1/TITUS-0.15.1-macos-x86_64.tar.gz"
    sha256 "d9071ed709822698e6e0f5c27a0ce9f36ddda824e23e0aadfd106a85fdb7e726"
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
