import os, sys
from playwright.sync_api import sync_playwright
port, out = sys.argv[1], sys.argv[2]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.path.expanduser("~/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell"))
    for size in ("phone", "laptop"):
        kw = ({"viewport": {"width": 1440, "height": 900}} if size == "laptop" else {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 2, "is_mobile": True, "has_touch": True})
        pg = b.new_context(color_scheme="light", timezone_id="America/Los_Angeles", locale="en-US", **kw).new_page()
        pg.goto(f"http://127.0.0.1:{port}/?token=demo-token"); pg.click('button[data-page="fleet"]')
        pg.wait_for_selector("#fleetp .bar, #fleetp .empty", timeout=20000)
        pg.wait_for_timeout(1500); print(pg.evaluate("[...document.querySelectorAll('#fleetp section')].map(s=>s.className).join(',')")); el = pg.locator("section.fp", has_text="TOKENS AND COST").first
        el.screenshot(path=f"{out}-{size}.png")
        print(size, pg.evaluate("document.documentElement.scrollWidth"), el.inner_text()[:600].replace("\n"," | "))
