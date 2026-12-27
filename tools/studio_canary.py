"""Check actual TITUS execution in a browser with all external requests denied."""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
MESSAGE = "Bonjour 東京, 2 carnets 🐕"


def validate(page, path, width):
    from titus import crypto

    errors = []

    def external(route):
        if route.request.url.startswith(("http:", "https:")):
            errors.append(route.request.url)
            route.abort()
        else:
            route.continue_()

    page.route("**/*", external)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.goto(path.as_uri())
    code = page.locator("#code")
    output = page.locator("#result")
    button = page.locator("#run")

    def finished(bad=False):
        page.wait_for_selector("#badge.ok,#badge.err", timeout=25000)
        actual = output.text_content().rstrip("\r\n")
        assert ("err" in page.locator("#badge").get_attribute("class")) == bad, actual
        return actual

    def execute(program, bad=False):
        code.fill(program)
        button.click()
        return finished(bad)

    from titus.demos import APPS, CASES

    for case in CASES:
        if case != "stock":
            page.select_option("#sample", case)
        for step, other in (("main", "before"), ("before", "main")):
            if step == "before":
                page.locator("#before").click()
            stdout = finished()
            assert code.input_value() == (APPS / case / (step + ".titus")).read_text(
                encoding="utf-8"
            )
            for name, actual in [
                (step, stdout),
                (other, page.locator("#reference").text_content().strip()),
            ]:
                expected = subprocess.check_output(
                    [sys.executable, "-m", "titus", APPS / case / (name + ".titus")],
                    cwd=ROOT,
                    text=True,
                    timeout=10,
                )
                assert actual == expected.strip(), (case, step, name, actual, expected)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.select_option("#sample", "stock")
    finished()
    assert "restant = 7" in execute(code.input_value().replace("quantity = 2", "quantity = 3"))
    assert "restant = 4" in page.locator("#reference").text_content()
    page.select_option("#sample", "orders")
    button.click()
    first = finished()
    assert first == "REFUS | 42 | 20 carnets\n1\n42 | 2 carnets", first
    page.locator("#change").click()
    assert finished() == "2\n42 | 2 carnets\n42 | 2 carnets"
    page.locator("#change").click()
    assert finished() == first
    for name in ("sign", "encrypt", "users", "shop", "math", "data", "lists", "blank"):
        page.select_option("#sample", name)
        button.click()
        out = finished()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        with page.expect_download() as download:
            page.locator("#download").click()
        with tempfile.TemporaryDirectory() as work:
            f = Path(work) / (name + ".titus")
            download.value.save_as(f)
            assert f.read_text(encoding="utf-8") == code.input_value()
            result = subprocess.run(
                [sys.executable, "-m", "titus", f],
                cwd=ROOT,
                text=True,
                capture_output=True,
                timeout=30,
                check=True,
            )
            assert result.stdout.rstrip("\r\n") == out, (result.stdout, out)
    assert execute("print text(0 * -1)") == "0"
    assert execute("function triple(x)\n  return x*3\nprint triple(172)") == "516"
    assert "line 2" in execute("a=1\nprint nobody", True)
    page.locator("#jump").click()
    assert code.evaluate("(c)=>c.selectionStart") == 4
    for file in (
        'allow read "doc"',
        'allow write "out"',
        'allow network "example.com"',
        'allow database "disk.db"',
        'allow key "demo.pem"',
    ):
        assert "browser:" in execute(file, True)
    assert "requires the CLI" in execute('print get_json("https://example.com")', True)
    sender, recipient = crypto.signing_keys(), crypto.encryption_keys()
    src = f'''k = signing_keys()
print k.public
print sign("{MESSAGE}", k.private)
print verify("{MESSAGE}", "{crypto.sign(MESSAGE, sender["private"])}", "{sender["public"]}")
print encrypt("{MESSAGE}", "{recipient["public"]}")
print k.private'''
    pub, proof, checked, box, masked = execute(src).splitlines()
    assert checked == "True" and masked == "<secret>"
    assert crypto.verify(MESSAGE, proof, pub)
    assert crypto.decrypt(box, recipient["private"]) == MESSAGE
    # Opening an uploaded file must leave it idle until explicitly run.
    page.locator("#file").set_input_files(
        {"name": "test.titus", "mimeType": "text/plain", "buffer": b"print 19+23"}
    )
    expect(code).to_have_value("print 19+23")
    expect(output).to_be_empty()
    code.press("Control+Enter")
    assert finished() == "42"
    if width > 1000:
        code.fill("for each n in range(0,200000)\n  for each i in range(0,1000)\n    a = i")
        button.click()
        button.click()
        expect(page.locator("#badge")).to_contain_text("arrêtée")
        expect(button).to_be_enabled(timeout=30000)
        assert execute("print 1+1") == "2"
    quick = (ROOT / "README.md").read_text(encoding="utf-8").split("## Move between")[0]
    examples = quick.split("```titus\n")[1:]
    assert len(examples) == 3
    for block in examples:
        program = block.split("```", 1)[0]
        expected = subprocess.check_output(
            [sys.executable, "-m", "titus", "run", "-"],
            cwd=ROOT,
            input=program,
            text=True,
            timeout=10,
        )
        assert execute(program) == expected.strip()
    assert not errors, errors
    print(
        f"PASS Chromium {page.context.browser.version} • {width}px • 5 incident pairs vs CLI • 9 original programs • 8 exports vs CLI • 3 README snippets vs CLI • edits • permissions • ML-DSA both ways • browser to CLI ML-KEM • zero external requests"
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--page", type=Path, default=ROOT / "titus/studio.html")
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
        for width, height in ((1360, 920), (375, 812)):
            page = browser.new_page(
                viewport={"width": width, "height": height}, accept_downloads=True
            )
            validate(page, args.page.resolve(), width)
            page.close()
        browser.close()


if __name__ == "__main__":
    main()
