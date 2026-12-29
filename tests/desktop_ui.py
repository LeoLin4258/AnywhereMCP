"""Check removed browser-console routes and virtual desktop takeover in the UI.

The gateway no longer serves web/dist (D2). Browser UI tests use the test-only
static host in ui_host.py; this file also asserts the removed routes on the
real gateway.
"""

import os
import shutil
import unittest
from pathlib import Path

import desktop
import integration
from playwright.sync_api import expect, sync_playwright
from ui_host import UiHost


class ConsoleRemoval(unittest.TestCase):
    def test_routes_removed(self):
        h = integration.Gateway()
        self.addCleanup(h.doCleanups)
        h.setUp()
        for path in (
            "/",
            "/index.html",
            "/app.js",
            "/app.css",
            "/manifest.webmanifest",
            "/sw.js",
            "/icon-192.png",
            "/icon-512.png",
        ):
            response = h.client.get(h.base + path)
            self.assertEqual(response.status_code, 404, path)
        state = h.client.post(
            h.base + "/api/state",
            json={},
            headers={"Authorization": "Bearer " + h.admin},
        )
        self.assertEqual(state.status_code, 200)


@unittest.skipUnless(shutil.which("chromium"), "requires Chromium on PATH")
class DesktopUi(unittest.TestCase):
    def test_takeover(self):
        h = integration.Gateway()
        self.addCleanup(h.doCleanups)
        h.setUp()
        desktop.configure(h)
        ui = UiHost(h)
        self.addCleanup(ui.close)
        pw = self.enterContext(sync_playwright())
        browser = pw.chromium.launch(
            executable_path=shutil.which("chromium"), headless=True
        )
        self.addCleanup(browser.close)
        p = browser.new_page(viewport={"width": 1280, "height": 1080})
        errors = []
        p.on("pageerror", lambda error: errors.append(str(error)))
        p.on("dialog", lambda dialog: dialog.accept())
        p.set_default_timeout(8000)
        p.goto(ui.base)
        p.get_by_label("Owner key").fill(h.admin)

        def click(text):
            p.get_by_role("button", name=text, exact=True).click()

        click("Open dashboard")
        click("Settings")
        click("Start desktop")
        preview = p.get_by_alt_text("Live application screen")
        expect(preview).to_be_visible()
        p.wait_for_function("document.querySelector('.screen img')?.naturalWidth===960")
        click("Share with agents")
        expect(p.get_by_text("Agent access enabled", exact=False)).to_be_visible()
        if os.getenv("AMCP_SHOTS"):
            p.screenshot(path=str(Path(os.environ["AMCP_SHOTS"]) / "desktop.png"))
        click("Take over")
        with p.expect_download() as download:
            p.get_by_text("Save PNG").click()
        self.assertTrue(download.value.path().read_bytes().startswith(b"\x89PNG"))
        click("Stop desktop")
        expect(preview).to_have_count(0)
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
