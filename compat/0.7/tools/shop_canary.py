"""Open the exported offline shop and verify its transactions and the displayed source."""

import os
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def test(browser, width):
    errors = []
    page = browser.new_page(viewport={"width": width, "height": 920}, offline=True)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "request", lambda r: errors.append(r.url) if r.url.startswith(("http:", "https:")) else None
    )
    loc = page.locator
    start = time.monotonic()
    page.goto((ROOT / "TITUS-Boutique.html").as_uri())
    expect(loc("#order")).to_be_enabled(timeout=20000)
    page.click("#order")
    expect(loc("#sales")).to_have_text("1")
    elapsed = time.monotonic() - start
    expect(loc("#books")).to_have_text("8 en stock")
    page.click("#retry")
    expect(loc(".replay")).to_have_count(2)
    page.click("#edit")
    expect(loc(".invalid")).to_have_count(1)
    expect(loc("#total")).to_have_text("13,00 €")
    expect(loc("#sales")).to_have_text("1")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if os.environ.get("SHOP_SCREEN"):
        page.screenshot(
            path=str(Path(os.environ["SHOP_SCREEN"]) / f"shop{width}.png"), full_page=True
        )
    page.click("#source summary")
    src = loc("#code").inner_text()
    expected = subprocess.check_output(
        [sys.executable, "-m", "titus", "run", "-"], input=src, text=True, cwd=ROOT
    )
    assert expected.splitlines() == [
        "applied",
        "replay",
        "replay",
        "invalid",
        "8",
        "15",
        "1",
        "1300",
    ]
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.click("#reset")
    page.click("#pen")
    page.click("#plus")
    page.click("#order")
    expect(loc("#pens")).to_have_text("12 en stock")
    expect(loc("#total")).to_have_text("5,40 €")
    assert not errors, errors
    print(
        f"PASS {width}px · first order in {elapsed:.2f}s · two retries, edit, CLI parity, second product, zero external requests"
    )
    page.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.environ.get("CHROMIUM"), args=["--no-sandbox"]
        )
        for width in (1340, 375):
            test(browser, width)
        browser.close()
