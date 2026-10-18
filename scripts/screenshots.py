"""Screenshot every web surface for design review.

Usage: uv run --with playwright python scripts/screenshots.py <label> [base_url]
Writes docs/design/<label>/*.png. Uses the installed Google Chrome (no browser download).
Run the app first with a throwaway DB, e.g.
  DATABASE_URL=sqlite:////tmp/spotline-shots.db uv run uvicorn app.main:app --port 8010
"""

import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

label = sys.argv[1] if len(sys.argv) > 1 else "shots"
base = sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:8010"
out = Path(__file__).resolve().parent.parent / "docs" / "design" / label
out.mkdir(parents=True, exist_ok=True)

PHONE = {
    "viewport": {"width": 360, "height": 740},
    "device_scale_factor": 2,
    "is_mobile": True,
    "has_touch": True,
}
DESK = {"viewport": {"width": 1440, "height": 900}}
LINES = ["YES", "1", "SNAP, it renews 11/15", "he just turned 15"]


def shot(page, name, **kw):
    page.screenshot(path=str(out / f"{name}.png"), **kw)
    print("wrote", name)


def settle(page, ms=600):
    page.wait_for_load_state("networkidle")
    time.sleep(ms / 1000)


with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome")

    # Fresh demo data in the throwaway DB.
    ctx = browser.new_context(**DESK)
    page = ctx.new_page()
    page.request.post(f"{base}/sim/reset")

    # 1. Landing, phone and desktop, EN and ES.
    for lang, suffix in (("", "en"), ("?lang=es", "es")):
        page.goto(f"{base}/{lang}")
        settle(page)
        shot(page, f"landing-desktop-{suffix}", full_page=True)
    ctx.close()

    ctx = browser.new_context(**PHONE)
    page = ctx.new_page()
    for lang, suffix in (("", "en"), ("?lang=es", "es")):
        page.goto(f"{base}/{lang}")
        settle(page)
        shot(page, f"landing-phone-{suffix}", full_page=True)

    # 2. Companion chat on a phone: enter through "try it right here", then a short conversation.
    page.goto(f"{base}/")
    page.locator("form.secondary button").click()
    page.wait_for_url("**/try*")
    settle(page, 1500)
    shot(page, "try-phone-hello")
    phone_value = page.locator("#phone").input_value()
    for line in LINES:
        before = page.locator("#thread .bubble").count()
        page.fill("input[name=body]", line)
        page.keyboard.press("Enter")
        # Wait for Spotline's reply (at least two new bubbles: the family's line and the answer).
        page.wait_for_function(
            "n => document.querySelectorAll('#thread .bubble').length >= n + 2",
            arg=before,
            timeout=30000,
        )
        page.wait_for_function("document.querySelectorAll('.htmx-request').length === 0")
        settle(page, 800)
    shot(page, "try-phone-conversation")
    page.locator("details.more > summary").click()
    settle(page, 300)
    shot(page, "try-phone-more")
    page.keyboard.press("Escape")
    ctx.close()

    # 3. Simulator console on a laptop, with that family's thread loaded.
    ctx = browser.new_context(**DESK)
    page = ctx.new_page()
    page.goto(f"{base}/sim")
    settle(page, 1000)
    page.fill("#phone", phone_value)
    page.locator("#phone").dispatch_event("change")
    settle(page, 1000)
    shot(page, "sim-desktop", full_page=True)
    page.goto(f"{base}/nav")
    settle(page, 1000)
    shot(page, "nav-desktop", full_page=True)
    ctx.close()
    browser.close()
print("done ->", out)
