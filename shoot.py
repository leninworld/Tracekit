"""Screenshot the FLEET page of a running demo viewer.

usage: shoot.py PORT OUTDIR PREFIX [--range 7d] [--states laptop-light,laptop-dark,phone-light,phone-dark]
Laptop: a 1440 px wide viewport; phone: Playwright's device emulation at 390 x 844 (as Chrome DevTools' device toolbar
does), both in America/Los_Angeles. Each shot is the FLEET page, full height.
"""
import os
import sys

from playwright.sync_api import sync_playwright

port, outdir, prefix = sys.argv[1], sys.argv[2], sys.argv[3]
rng = sys.argv[sys.argv.index("--range") + 1] if "--range" in sys.argv else "7d"
states = (sys.argv[sys.argv.index("--states") + 1] if "--states" in sys.argv
          else "laptop-light,laptop-dark,phone-light,phone-dark").split(",")
os.makedirs(outdir, exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch()
    for state in states:
        size, scheme = state.split("-")
        kw = ({"viewport": {"width": 1440, "height": 900}} if size == "laptop"
              else {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 3, "is_mobile": True, "has_touch": True})
        ctx = browser.new_context(color_scheme=scheme, timezone_id="America/Los_Angeles", locale="en-US", **kw)
        page = ctx.new_page()
        page.goto(f"http://127.0.0.1:{port}/?token=demo-token")
        page.wait_for_selector('button[data-page="fleet"]', timeout=20000)
        page.click('button[data-page="fleet"]')
        page.wait_for_selector("#fleetp .bar, #fleetp .empty", timeout=20000)
        if rng != "7d":
            page.click(f'#fleetp button[data-fr="{rng}"]')
            page.wait_for_timeout(500)
        page.wait_for_timeout(800)
        if size == "laptop":   # the FLEET panel scrolls inside the page: make the window as tall as its content
            extra = page.evaluate("(e => e.scrollHeight - e.clientHeight)(document.getElementById('fleetp'))")
            if extra > 0:
                page.set_viewport_size({"width": 1440, "height": 900 + extra})
                page.wait_for_timeout(500)
        width = page.evaluate("document.documentElement.scrollWidth")
        page.screenshot(path=os.path.join(outdir, f"{prefix}-{state}.png"), full_page=True)
        print(state, "scrollWidth", width)
        ctx.close()
    browser.close()
