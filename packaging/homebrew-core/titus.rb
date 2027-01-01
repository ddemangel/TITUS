class Titus < Formula
  desc "Native compiler for TITUS with SQLite and signed messages"
  homepage "https://github.com/ddemangel/TITUS"
  url "https://github.com/ddemangel/TITUS/releases/download/v0.15.1/TITUS-0.15.1-source.tar.gz"
  version "0.15.1"
  sha256 "a0f72b7c52f0e8c5fc8f9ef853294b89b9f410d9d226259c7cf9f219a1c8dc39"
  license "MIT"

  depends_on "openssl@3"
  uses_from_macos "sqlite"
  uses_from_macos "zlib"

  def install
    if OS.mac?
      # The release script looks up OpenSSL through brew, outside the build sandbox.
      inreplace "selfhost/desktop/build.sh", "$(brew --prefix openssl@3)", Formula["openssl@3"].opt_prefix.to_s
      system "sh", "selfhost/desktop/build.sh"
      target = Hardware::CPU.arm? ? "arm64" : "x86_64"
      libexec.install "platforms/macos-#{target}/bin", "platforms/macos-#{target}/lib"
    else
      system "make", "-C", "selfhost", "verify"
      (libexec/"bin").install "selfhost/build/bin/titus"
      libexec.install "selfhost/build/lib"
    end
    bin.install_symlink libexec/"bin/titus"
  end

  test do
    assert_equal "TITUS #{version}", shell_output("#{bin}/titus --version").strip
    (testpath/"basket.titus").write "print dot([2, 1], [650, 180])\n"
    system bin/"titus", "build", "basket.titus", "-o", "basket"
    assert_equal "1480", shell_output("./basket").strip
  end
end
