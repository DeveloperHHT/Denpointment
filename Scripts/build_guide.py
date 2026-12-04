"""Builds Docs/User-Guide.pdf from Docs/User-Guide.html with Chromium (Playwright).

    .venv/bin/pip install playwright && .venv/bin/playwright install chromium
    .venv/bin/python Scripts/build_guide.py

Take fresh screenshots first (Scripts/screenshots.py) when the interface has changed.
"""
from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    source = ROOT / "Docs" / "User-Guide.html"
    target = ROOT / "Docs" / "User-Guide.pdf"
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(source.as_uri(), wait_until="load")
        page.evaluate("Promise.all([...document.images].map(i => i.decode().catch(() => null)))")
        page.pdf(path=str(target), prefer_css_page_size=True, print_background=True)
        browser.close()
    print(f"Wrote {target}")


if __name__ == "__main__":
    main()
