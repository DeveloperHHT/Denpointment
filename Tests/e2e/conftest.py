"""Browser tests: a real server on a free port, a fresh demo database for every test, Chromium through Playwright.

They need `playwright install chromium` and are skipped when Playwright is not installed.
Run only these with `pytest Tests/e2e`, leave them out with `pytest -m "not e2e"`.
"""
from __future__ import annotations

import threading
from typing import Callable, Iterator, List

import pytest

playwright_sync = pytest.importorskip("playwright.sync_api")

from werkzeug.serving import make_server  # noqa: E402

from Tests.conftest import DENTIST, PATIENT, PATIENT_FREE, build_app  # noqa: E402

PASSWORD = "demo1234"


def pytest_collection_modifyitems(items):
    for item in items:
        if "e2e" in item.nodeid:
            item.add_marker(pytest.mark.e2e)


@pytest.fixture()
def base_url(tmp_path) -> Iterator[str]:
    server = make_server("127.0.0.1", 0, build_app(tmp_path, csrf=True), threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    thread.join(timeout=5)


@pytest.fixture(scope="session")
def browser():
    with playwright_sync.sync_playwright() as p:
        chromium = p.chromium.launch()
        yield chromium
        chromium.close()


@pytest.fixture()
def problems() -> List[str]:
    """Console errors, uncaught exceptions and failed requests collected while a test runs."""
    return []


@pytest.fixture()
def open_page(browser, base_url, problems) -> Iterator[Callable[..., object]]:
    contexts = []

    def opener(email: str = "", mobile: bool = False, theme: str = "light"):
        options = {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True} if mobile \
            else {"viewport": {"width": 1280, "height": 860}}
        context = browser.new_context(**options)
        contexts.append(context)
        context.add_init_script(f"if (!localStorage.getItem('denpointment-theme')) localStorage.setItem('denpointment-theme', '{theme}')")
        page = context.new_page()
        page.on("console", lambda m: problems.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: problems.append(str(e)))
        page.on("requestfailed", lambda r: problems.append(f"request failed: {r.url}"))
        page.base = base_url
        if email:
            page.goto(base_url + "/")
            page.fill("#email", email)
            page.fill("#password", PASSWORD)
            page.click("button[type=submit]")
            page.wait_for_url("**/dashboard")
        return page

    yield opener
    for context in contexts:
        context.close()


__all__ = ["DENTIST", "PATIENT", "PATIENT_FREE"]
