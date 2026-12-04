"""Takes the screenshots for the user guide (and a visual check) from a running demo server.

    .venv/bin/python main.py --demo --port 5057
    .venv/bin/python Scripts/screenshots.py http://127.0.0.1:5057 Docs/Images [light|dark|mobile]

Playwright is only needed for this script: `.venv/bin/pip install playwright && .venv/bin/playwright install chromium`.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from playwright.sync_api import Browser, Page, sync_playwright

PASSWORD = "demo1234"
ACCOUNTS = {
    "patient": "patient@denpointment.example",
    "free": "patient2@denpointment.example",
    "fresh": "fresh@denpointment.example",
    "dentist": "dentist@denpointment.example",
}
SETS: Dict[str, Tuple[str, dict]] = {
    "light": ("light", {"viewport": {"width": 1440, "height": 900}, "device_scale_factor": 1.5}),
    "dark": ("dark", {"viewport": {"width": 1440, "height": 900}, "device_scale_factor": 1.5}),
    "mobile": ("mobile", {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 2, "is_mobile": True, "has_touch": True}),
}


class Shots:
    def __init__(self, browser: Browser, base: str, out: Path) -> None:
        self.browser, self.base, self.out = browser, base, out
        self.problems: List[str] = []
        self.saved: List[str] = []

    def _open(self, context: dict, theme: str, email: Optional[str]) -> Tuple[object, Page]:
        ctx = self.browser.new_context(**context)
        ctx.add_init_script(f"if (!localStorage.getItem('denpointment-theme')) localStorage.setItem('denpointment-theme', '{theme}')")
        page = ctx.new_page()
        page.on("console", lambda m: self.problems.append(f"console: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: self.problems.append(f"pageerror: {e}"))
        page.on("requestfailed", lambda r: self.problems.append(f"request failed: {r.url}"))
        if email:
            page.goto(self.base + "/")
            page.fill("#email", email)
            page.fill("#password", PASSWORD)
            page.click("button[type=submit]")
            page.wait_for_url("**/dashboard")
        return ctx, page

    def _shot(self, page: Page, name: str, full: bool = False) -> None:
        page.wait_for_timeout(900)  # let the entrance animations finish
        page.screenshot(path=str(self.out / f"{name}.png"), full_page=full)
        overflow = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        if overflow > 0:
            self.problems.append(f"{name}: page is {overflow}px wider than the screen")
        self.saved.append(name)

    def scenes(self, suffix: str, context: dict) -> None:
        theme = "dark" if suffix == "dark" else "light"
        b = self.base
        ctx, page = self._open(context, theme, None)
        page.goto(b + "/")
        self._shot(page, f"login-{suffix}")
        page.goto(b + "/register")
        self._shot(page, f"register-{suffix}", full=True)
        ctx.close()

        ctx, page = self._open(context, theme, ACCOUNTS["patient"])
        self._shot(page, f"patient-dashboard-{suffix}")
        page.goto(b + "/appointments")
        self._shot(page, f"patient-appointments-{suffix}", full=True)
        page.goto(b + "/profile/")
        self._shot(page, f"profile-{suffix}", full=True)
        page.goto(b + "/profile/addresses/add")
        self._shot(page, f"address-form-{suffix}")
        page.goto(b + "/appointments")
        detail = page.locator("a:has-text('Details')").first.get_attribute("href")
        if detail:
            page.goto(b + detail)
            self._shot(page, f"patient-treatment-{suffix}")
        ctx.close()

        ctx, page = self._open(context, theme, ACCOUNTS["free"])
        page.goto(b + "/appointments/book")
        page.locator(".choice").first.click()
        page.locator(".hours .choice").nth(2).click()
        self._shot(page, f"book-{suffix}", full=True)
        ctx.close()

        ctx, page = self._open(context, theme, ACCOUNTS["fresh"])
        self._shot(page, f"fresh-dashboard-{suffix}")
        ctx.close()

        ctx, page = self._open(context, theme, ACCOUNTS["dentist"])
        self._shot(page, f"dentist-dashboard-{suffix}")
        page.goto(b + "/dentist/appointments/today")
        self._shot(page, f"today-{suffix}")
        add = page.locator("a:has-text('Add treatment')").first.get_attribute("href")
        page.goto(b + add)
        page.fill("#action", "dental filling")
        page.fill("#complaint", "toothache")
        page.fill("#charge", "120")
        self._shot(page, f"treatment-form-{suffix}")
        page.goto(b + "/dentist/appointments/today")
        page.goto(b + page.locator("a:has-text('Medicines')").first.get_attribute("href"))
        self._shot(page, f"medicines-{suffix}")
        for name, url, full in (("upcoming", "/dentist/appointments/upcoming", False), ("history", "/dentist/treatments", True),
                                ("holidays", "/dentist/holidays", True), ("holiday-form", "/dentist/holidays/add", False),
                                ("patient-profile", "/dentist/patients/1", True), ("statistics", "/dentist/statistics", True)):
            page.goto(b + url)
            self._shot(page, f"{name}-{suffix}", full)
        ctx.close()


def main() -> int:
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5000"
    out = Path(sys.argv[2] if len(sys.argv) > 2 else "Docs/Images")
    only = sys.argv[3] if len(sys.argv) > 3 else None
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        shots = Shots(browser, base, out)
        for key, (suffix, context) in SETS.items():
            if only and only != key:
                continue
            shots.scenes(suffix, context)
        browser.close()
    print(f"{len(shots.saved)} screenshots in {out}")
    for problem in sorted(set(shots.problems)):
        print("PROBLEM:", problem)
    return 1 if shots.problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
