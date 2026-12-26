"""Verify the offline demo, generated source and browser behavior at two sizes."""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--native", action="store_true", help="also compile and run each exported file"
    )
    parser.add_argument("--page", type=Path, default=ROOT / "site/index.html")
    args = parser.parse_args()
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as work:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
        for width, height in [(1440, 940), (375, 812)]:
            page = browser.new_page(
                viewport={"width": width, "height": height}, accept_downloads=True
            )
            errors = []
            page.on("pageerror", lambda e, errors=errors: errors.append(str(e)))
            page.on(
                "console",
                lambda msg, errors=errors: errors.append(msg.text) if msg.type == "error" else None,
            )
            page.on(
                "request",
                lambda req, errors=errors: (
                    errors.append(req.url) if req.url.startswith(("http:", "https:")) else None
                ),
            )
            page.goto(args.page.resolve().as_uri())

            def check(text, page=page):
                expect(page.locator("#status")).to_contain_text("✓", timeout=10000)
                expect(page.locator("#result")).to_contain_text(text)
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

            def export(mode, page=page, work=work):
                with page.expect_download() as downloaded:
                    page.locator("#download").click()
                f = Path(work) / downloaded.value.suggested_filename
                assert f.stem == mode
                downloaded.value.save_as(f)

                def command(argv):
                    result = subprocess.run(
                        argv, cwd=ROOT, text=True, timeout=30, capture_output=True, check=True
                    )
                    assert not result.stderr, result.stderr
                    return result.stdout.strip()

                reference = command([sys.executable, "-m", "titus", "run", f])
                command([sys.executable, "-m", "titus", "check", f])
                if args.native:
                    command([sys.executable, "-m", "titus", "build", f])
                    native = command([f.with_suffix("")])
                    if mode == "encrypt":
                        assert reference.startswith("titus1.") and native.startswith("titus1.")
                        assert reference.splitlines()[1:] == native.splitlines()[1:]
                    else:
                        assert reference == native
                return reference

            check("False")
            assert export("sign") == "True\nFalse\n<secret>"
            page.locator("#first").fill('Zoé {{a}} "test" {order} 東京')
            page.locator("#options button").first.click()
            check("True")
            assert export("sign") == "True\nTrue\n<secret>"
            page.locator("#reset").click()
            check("False")
            page.locator("[data-tab=encrypt]").click()
            check("titus1.")
            page.locator("#first").fill('Été à Nice "🐕" {keys.private}')
            page.locator("#go").click()
            check("Été à Nice")
            assert 'Été à Nice "🐕" {keys.private}' in export("encrypt")
            page.locator("[data-tab=shop]").click()
            check("Lignes")
            assert export("shop") == "0"
            page.locator("#options button").first.click()
            check("→  Alice")
            assert export("shop") == "1"
            page.locator("#lang").click()
            check("Rows")
            page.locator("#install").click()
            expect(page.locator("#commands")).to_contain_text("shop.titus")
            page.locator("#close").click()
            page.locator("#more").click()
            expect(page.locator("#credits")).to_be_visible()
            page.locator("#close").click()
            assert not errors, errors
            print(
                f"PASS Chromium {browser.version} • {width}x{height} • 3 scenarios • 5 exports • no HTTP requests"
            )
            page.close()
        browser.close()


if __name__ == "__main__":
    main()
