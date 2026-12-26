"""Optional Chromium UI check, separate from the standard-library tests."""
from http.server import HTTPServer
import os
from threading import Thread

from playwright.sync_api import sync_playwright
from examples.reviewer_exercise import Handler


def main():
    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, executable_path=os.getenv("CHROMIUM"))
            for viewport in ({"width": 1280, "height": 900}, {"width": 390, "height": 844}):
                page = browser.new_page(viewport=viewport)
                requests, errors = [], []
                page.on("request", lambda req: requests.append(req.url))
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(url)

                def expect(state, thresholds):
                    page.wait_for_function(
                        """([state, thresholds]) =>
                           document.querySelector('#status').textContent === state &&
                           thresholds.every((value, index) =>
                             document.querySelectorAll('#rows tr')[index]?.textContent.includes(value))""",
                        arg=[state, thresholds],
                    )

                expect("APPLIED", ["8 → 20 GB", "8 → 8 GB"])
                for case in ("seller", "direction", "scope", "quantity"):
                    with page.expect_response(lambda r: r.url == url + "evaluate") as observed:
                        page.click(f"button[data-case={case}]")
                    assert observed.value.json()["status"] == "HELD"
                    expect("HELD", ["8 → 8 GB", "8 → 8 GB"])
                with page.expect_response(lambda r: r.url == url + "evaluate") as observed:
                    page.click("button[data-case=local]")
                assert observed.value.json()["status"] == "APPLIED"
                expect("APPLIED", ["8 → 20 GB", "8 → 8 GB"])
                page.locator("#offer").select_option("B")
                page.locator("#target").select_option("B")
                page.locator("#words").fill("I need RAM at least 26 GB")
                page.locator("#quote").fill("RAM at least 26 GB")
                page.locator("#value").fill("26")
                with page.expect_response(lambda r: r.url == url + "evaluate") as observed:
                    page.get_by_role("button", name="Evaluate with actual source guards").click()
                assert observed.value.json()["status"] == "APPLIED"
                expect("APPLIED", ["8 → 8 GB", "8 → 26 GB"])
                assert "Fits → Fails" in page.locator("#rows tr").nth(1).inner_text()
                words = page.locator("#words")
                words.press("Control+End")
                page.keyboard.insert_text(". Cancel that.")
                assert page.locator("#status").inner_text() == "Edited"
                assert page.locator("#rows tr").count() == 0
                for _ in range(6):
                    page.keyboard.press("Tab")
                assert page.locator("button[type=submit]:focus").count() == 1
                with page.expect_response(url + "evaluate") as observed:
                    page.keyboard.press("Enter")
                assert observed.value.json()["status"] == "HELD"
                expect("HELD", ["8 → 8 GB", "8 → 8 GB"])
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert not errors, errors
                assert all(request.startswith(url) for request in requests), requests
                print(f"PASS {viewport['width']}px: presets, fresh input, keyboard withdrawal, no external requests")
                page.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(2)


if __name__ == "__main__":
    main()
