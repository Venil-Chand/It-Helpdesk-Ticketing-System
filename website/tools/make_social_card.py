"""
Render the website's share image and home-screen icon from their HTML
templates in this folder:

    social-card.html      -> public/assets/img/social-card.png (1200 x 630)
    apple-touch-icon.html -> public/assets/img/apple-touch-icon.png (180 x 180)

Run it after changing a template, the fonts or the screenshots:

    python website/tools/make_social_card.py

It needs Playwright with Chromium, the browser-test dependency already
listed in e2e/requirements.txt (see CONTRIBUTING.md). Nothing is fetched
from the network: the templates only use files from website/public.
"""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

TOOLS = Path(__file__).resolve().parent
IMAGES = TOOLS.parent / "public" / "assets" / "img"

RENDERS = (
    ("social-card.html", "social-card.png", 1200, 630),
    ("apple-touch-icon.html", "apple-touch-icon.png", 180, 180),
)


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            for template, output, width, height in RENDERS:
                page = browser.new_page(viewport={"width": width, "height": height},
                                        device_scale_factor=1)
                # Block anything that is not a local file
                page.route("**/*", lambda route: route.continue_()
                           if route.request.url.startswith("file://")
                           else route.abort())
                page.goto((TOOLS / template).as_uri())
                page.wait_for_load_state("load")
                page.evaluate("document.fonts.ready.then(() => true)")
                target = IMAGES / output
                page.screenshot(path=str(target), type="png")
                page.close()
                print(f"{target.relative_to(TOOLS.parents[1])}  {width}x{height}  "
                      f"{target.stat().st_size // 1024} KiB")
        finally:
            browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
