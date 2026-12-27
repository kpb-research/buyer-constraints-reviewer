"""Run from the repository root. Exercises real file downloads and two fresh servers."""
import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

from examples.buying.snapshots import decode, encode, verify


@contextmanager
def server(store):
    proc = subprocess.Popen([sys.executable, "-B", "-m", "examples.reviewer_exercise", "--serve",
                             "--port", "0", "--review-store", str(store)],
                            stdout=subprocess.PIPE, text=True)
    try:
        url = re.search("http://127.0.0.1:[0-9]+", proc.stdout.readline())[0]
        print("Process", proc.pid, url)
        yield url
    finally:
        proc.terminate()
        proc.wait(timeout=5)


def page_for(browser, origin, errors, width=1320):
    page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
    page.set_default_timeout(7000)
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda req: errors.append(req.url) if not req.url.startswith(origin + "/") else None)
    return page


def download(page, link, out):
    with page.expect_download() as event:
        page.locator("#" + link).click()
    artifact = event.value
    assert artifact.failure() is None
    artifact.save_as(out / artifact.suggested_filename)
    blob = (out / artifact.suggested_filename).read_bytes()
    print(artifact.suggested_filename, len(blob), sha256(blob).hexdigest())
    return blob


def rendered(page, doc):
    result = doc["payload"]["result"]
    symbol = "Rp" if doc["payload"]["case"]["currency"] == "IDR" else "$"
    assert page.locator("#results").is_visible()
    assert page.url.endswith("?rev=" + doc["revision"])
    assert doc["revision"][:12] in page.locator("#identity").inner_text()
    rows = page.locator("#actual tbody tr")
    assert rows.count() == 3
    for index, slot in enumerate("NAB"):
        offer = result["offers"][slot]
        cells = rows.nth(index).locator("td").all_text_contents()
        assert cells[5] == offer["fit"]
        for name, displayed in zip(("price", "delivered", "repair", "all_in"), cells):
            actual = offer[name]
            if actual is None:
                assert displayed == "Unknown"
            else:
                assert displayed == f"{symbol}{actual:,}", (name, actual, displayed)
        if slot != "N":
            screen = page.locator("#screen-" + slot).inner_text()
            assert offer["review"] in screen
            if offer["d141"]:
                assert offer["d141"]["status"] in screen
                assert offer["d142"]["objective"]["status"] in screen
    assert not result["answer"]["purchase_authorized"]
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def submit(page, origin, action, route="evaluate"):
    with page.expect_response(origin + "/compare/" + route) as event:
        action()
    response = event.value
    assert response.status == 200, response.text()
    # File-backed requests may be evicted from Chromium's inspector cache.
    # Read the actual revision selected by the visible application instead.
    page.locator('#state[data-kind="ready"]').wait_for()
    rev = re.search(r"[?]rev=([0-9a-f]{64})$", page.url)[1]
    with urlopen(origin + "/compare/snapshot/" + rev + ".json", timeout=5) as saved:
        doc = decode(saved.read())
    if route == "evaluate":
        assert response.request.post_data_json == doc["payload"]["case"]
    rendered(page, doc)
    return doc


def edit_repair(page, origin, amount):
    box = page.locator("#A-inspection-repair")
    box.press("Control+a")
    page.keyboard.type(str(amount))
    assert page.locator("#results").is_hidden()
    assert not page.locator("#receipt-link").get_attribute("href")
    return submit(page, origin, lambda: box.press("Enter"))


def decision_controls(page, origin, initial):
    from checks.test_value import economics

    def compare():
        return submit(page, origin, lambda: page.locator("#evaluate").press("Enter"))["payload"]["result"]

    def load(case):
        data = dict(name="new-case.json", mimeType="application/json", buffer=encode(case))
        return submit(page, origin, lambda: page.locator("#file").set_input_files(data), "open")

    original = initial["payload"]["case"]
    # Hold a real response behind a later edit. Neither its result nor links may return.
    pending = []
    page.route(origin + "/compare/evaluate", lambda route: pending.append(route), times=1)
    with page.expect_request(origin + "/compare/evaluate"):
        page.locator("#evaluate").press("Enter")
    box = page.locator("#A-inspection-repair")
    box.fill("600000")
    with page.expect_response(origin + "/compare/evaluate") as event:
        pending[0].continue_()
    assert event.value.json()["revision"] == initial["revision"]
    page.wait_for_load_state("networkidle")
    assert page.locator("#results").is_hidden()
    assert not page.locator("#inputs-link").get_attribute("href")
    assert not page.locator("#receipt-link").get_attribute("href")
    assert compare()["answer"]["selected"] == ["B"]
    print("PASS delayed response never restores a superseded decision or export")

    new = economics()
    doc = load(new)
    assert doc["payload"]["case"] == new
    for goal, expected in [("Least spend","A"), ("Most output","N"), ("Output per cost","B")]:
        page.locator("#buyer-goal").select_option(goal)
        r = compare()
        assert r["answer"]["selected"] == [expected]
        assert page.locator("#summary h2").inner_text().startswith(expected + " ")
    page.locator("#panel-A").click()
    page.locator("#A-test summary").click()
    page.locator("#A-test-protocol").select_option("cpu-multi-v6")
    for key in ("value","basis","source"):
        assert page.locator("#A-test-" + key).input_value() == ""
    assert compare()["offers"]["A"]["capacity"] is None
    page.locator("#A-inspection summary").click()
    page.locator("#A-inspection-cost_currency").select_option("IDR")
    assert box.input_value() == ""
    assert "IDR" in page.locator('label[for="A-inspection-repair"]').inner_text()
    page.locator("#panel-Brief").click()
    page.locator("#buyer-budget_currency").select_option("IDR")
    assert page.locator("#buyer-budget").input_value() == ""
    assert compare()["answer"]["selected"] == []
    print("PASS three distinct buyer goals, monetary denominations and protocol edits")

    replacement = decode(encode(original))
    replacement["offers"]["A"]["unit"] = "A-300"
    load(replacement)
    assert "loose hinge" not in page.locator("#preference").inner_text()
    assert "Inspection notes · Unknown" in page.locator("#preference").inner_text()
    tie = decode(encode(original))
    tie["offers"]["A"]["inspection"]["repair"] = 950000
    tie["offers"]["A"]["test"]["value"] = 88
    doc = load(tie)
    assert doc["payload"]["result"]["answer"]["quant"] == ["A", "B"]
    assert "A and B tie · B leads on preference" in page.locator("#summary h2").inner_text()
    assert "leads on measured value" not in page.locator("#mobile-verdict").text_content()
    print("PASS exact tie attributed to preference, replacement does not inherit condition notes")


def test_browser(browser, store, out):
    errors = []
    with server(store) as origin:
        page = page_for(browser, origin, errors)
        first = submit(page, origin, lambda: page.goto(origin + "/compare"))
        assert first["payload"]["result"]["answer"]["selected"] == ["A"]
        old = first["revision"]
        public = download(page, "public-key", out)
        assert public == (store / "verify.pub").read_bytes()
        original = download(page, "receipt-link", out)
        assert decode(download(page, "inputs-link", out)) == first["payload"]["case"]
        assert verify(decode(original), public) == old
        assert original == encode(first)
        page.screenshot(path=out / "initial.png", full_page=True)
        changed = edit_repair(page, origin, 600000)
        r1, r2 = [doc["payload"]["result"] for doc in (first, changed)]
        assert r2["answer"]["selected"] == ["B"]
        assert r2["offers"]["A"]["all_in"] == 8100000
        assert all(r1["offers"][s] == r2["offers"][s] for s in ("N", "B"))
        assert "Unchanged unit records and outcomes · N and B" in page.locator("#summary").inner_text()
        assert verify(decode(download(page, "receipt-link", out)), public) == changed["revision"]
        assert decode(download(page, "inputs-link", out)) == changed["payload"]["case"]
        page.screenshot(path=out / "revised.png", full_page=True)
        # Repeated edits exercise live form bindings, one unit of currency apart.
        for amount, lead in [(181818, "A"), (181819, "B")]:
            doc = edit_repair(page, origin, amount)
            assert doc["payload"]["result"]["answer"]["selected"] == [lead]
        inputs = decode(download(page, "inputs-link", out))
        assert inputs == doc["payload"]["case"]
        assert "result" not in inputs and "proof" not in inputs
        inputs["offers"]["A"]["inspection"]["repair"] = 387654
        inputs["offers"]["B"]["delivery"]["fees"] = None
        inputs["offers"]["B"]["inspection"]["wear"] = "Test <b>text</b> is a note"
        new_file = out / "edited-inputs.json"
        new_file.write_bytes(encode(inputs))
        fresh = submit(page, origin, lambda: page.locator("#file").set_input_files(new_file), "open")
        assert fresh["payload"]["case"] == inputs
        result = fresh["payload"]["result"]
        assert result["offers"]["A"]["all_in"] == 7887654
        assert result["offers"]["B"]["delivered"] is None
        assert result["offers"]["B"]["d142"]["objective"]["status"] == "ABSTAIN"
        assert page.locator("#preference b").count() == 0
        assert page.locator("#A-inspection-repair").input_value() == "387654"
        assert verify(decode(download(page, "receipt-link", out)), public) == fresh["revision"]
        page.screenshot(path=out / "missing-fee.png", full_page=True)
        print("PASS live keyboard flip, ±1 boundary, actual edited file and unknown fee")
        # Confirm an imported receipt cannot change a decision or claim authority.
        forged = decode(original)
        forged["payload"]["result"]["answer"]["purchase_authorized"] = True
        with page.expect_response(origin + "/compare/open") as event:
            page.locator("#file").set_input_files(dict(name="altered.json", mimeType="application/json",
                                                        buffer=encode(forged)))
        assert event.value.status == 400
        page.locator('#state[data-kind="error"]').wait_for()
        assert page.locator("#results").is_hidden()
        page.close()

    # New server, new context and a historical URL. No re-evaluation before the first export.
    with server(store) as origin:
        page = page_for(browser, origin, errors)
        requests, downloads = [], []
        page.on("download", lambda download: downloads.append(download.url))
        page.on("request", lambda req: requests.append((req.method, req.url)))
        page.goto(origin + "/compare?rev=" + old)
        page.locator("#results").wait_for()
        rendered(page, first)
        assert all(method == "GET" for method, url in requests)
        cold = out / "cold"
        cold.mkdir()
        received = download(page, "receipt-link", cold)
        assert received == original and verify(decode(received), public) == old
        assert downloads == [origin + "/compare/receipt/" + old + ".json"], downloads
        print("PASS first download from cold server is the exact older signature and bytes")
        decision_controls(page, origin, first)
        opened = submit(page, origin, lambda: page.locator("#file").set_input_files(
            out / ("receipt-" + old + ".json")), "open")
        assert encode(opened) == original
        print("PASS actual signed download reopened in its original store after restart")
        page.locator("#panel-RAM").click()
        page.locator("#use-edit").check()
        page.locator("#edit-text").fill("For B only, I need RAM at least 27 GB")
        page.locator("#edit-quote").fill("RAM at least 27 GB")
        page.locator("#edit-value").fill("27")
        held = submit(page, origin, lambda: page.locator("#evaluate").press("Enter"))
        assert held["payload"]["result"]["ram_edit"]["status"] == "HELD"
        assert held["payload"]["result"]["offers"] == r1["offers"]
        page.locator("#edit-offer").select_option("B")
        page.locator("#edit-target").select_option("B")
        applied = submit(page, origin, lambda: page.locator("#evaluate").press("Enter"))
        after = applied["payload"]["result"]
        assert after["ram_edit"]["status"] == "APPLIED"
        assert after["offers"]["B"]["minimum_ram_gb"] == 27 and after["offers"]["B"]["fit"] == "FAIL"
        assert after["offers"]["A"] == r1["offers"]["A"]
        page.locator("#edit-text").fill("For B only, I need RAM at least 27 GB. Cancel that.")
        undo = submit(page, origin, lambda: page.locator("#evaluate").press("Enter"))
        assert undo["payload"]["result"]["offers"] == r1["offers"]
        for mode in ("Qualt", "Quant"):
            page.locator("#buyer-mode").select_option(mode)
            other = submit(page, origin, lambda: page.locator("#evaluate").press("Enter"))
            assert other["payload"]["result"]["answer"]["selected"] == (["B"] if mode == "Qualt" else ["A"])
        page.close()
        print("PASS live comparison RAM isolation, withdrawal and mode changes")
        mobile = page_for(browser, origin, errors, width=390)
        mobile.goto(origin + "/compare?rev=" + old)
        mobile.locator("#results").wait_for()
        rendered(mobile, first)
        assert mobile.locator("#mobile-verdict").bounding_box()["y"] < 844
        mobile.screenshot(path=out / "mobile.png")
        for selector in ("Brief", "N", "A", "B", "Market", "RAM"):
            mobile.locator("#panel-" + selector).click()
            assert mobile.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert edit_repair(mobile, origin, 600000)["revision"] == changed["revision"]
        mobile.close()
        # Test a damaged copy inside a disposable test store, not a real review store.
        (store / (old + ".json")).write_bytes(b"{}")
        from urllib.error import HTTPError
        try:
            urlopen(origin + "/compare/receipt/" + old + ".json", timeout=3)
        except HTTPError as error:
            assert error.code == 400
        else:
            raise AssertionError("Damaged receipt was served")
        assert not errors, errors
        print("PASS mobile, corrupt archive refused, zero page errors and external requests")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, help="New directory for the public synthetic downloads and screenshots")
    args = parser.parse_args()
    with TemporaryDirectory() as root, sync_playwright() as pw:
        out = args.out or (Path(root) / "exports")
        out.mkdir(parents=True)
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or shutil.which("chromium"))
        print("Chromium", browser.version)
        try:
            test_browser(browser, Path(root) / "disposable-store", out)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
