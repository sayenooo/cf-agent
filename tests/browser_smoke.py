"""Real Chromium smoke test with deterministic local data; no live API requests."""
import tempfile
import threading
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright, expect
from cf_agent.dashboard import make_server

def main():
    with tempfile.TemporaryDirectory() as tmp, patch("cf_agent.dashboard.require_practice"), \
            make_server(0,Path(tmp)/"web") as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch()
                page=browser.new_page(viewport={"width":1280,"height":900})
                errors=[]
                page.on("pageerror",lambda err:errors.append(str(err)))
                page.goto("http://"+server.authority)
                expect(page.locator("#load")).to_be_enabled()
                expect(page.locator("#sessionList")).to_contain_text("No saved workspaces")
                page.locator("#url").fill("https://codeforces.com/problemset/problem/4/A")
                page.locator("#practice").check()
                page.get_by_text("Manual statement fallback",exact=True).click()
                page.locator("#manualStatement").fill("Local smoke fixture")
                page.locator("#manualSamples").fill('[{"input":"8\\n","output":"YES\\n"}]')
                page.locator("#manual").click()
                expect(page.locator("#statement")).to_have_text("Local smoke fixture")
                page.locator("#code").fill("fun main() {}")
                page.locator("#backend").select_option("wsl")
                expect(page.locator("#test")).to_be_disabled()
                page.locator("#trustedCode").check()
                expect(page.locator("#test")).to_be_enabled()
                expect(page.locator("#repair")).to_be_disabled()
                page.locator("#code").fill("fun main() { }")
                expect(page.locator("#trustedCode")).not_to_be_checked()
                expect(page.locator("#test")).to_be_disabled()
                page.locator("#code").fill("fun main() {}")
                page.locator("#saveDraft").click()
                expect(page.locator("#sessionNote")).to_have_text("Workspace saved locally.")
                page.reload()
                expect(page.locator("#code")).to_have_value("fun main() {}")
                expect(page.locator("#practice")).not_to_be_checked()
                page.locator("#refreshBench").click()
                expect(page.locator("#modelStudies")).to_contain_text("No completed live model studies")
                assert not errors,errors
                browser.close()
        finally:
            server.shutdown()
            thread.join(timeout=3)

if __name__=="__main__":
    main()
