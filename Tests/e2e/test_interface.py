"""The interface in a real browser: sign in, theme, mobile menu, booking, confirm dialog, glass effect, layout."""
from __future__ import annotations

import re

import pytest
from playwright.sync_api import expect

from .conftest import DENTIST, PATIENT, PATIENT_FREE


def test_wrong_password_shows_an_error_and_a_right_one_a_welcome(open_page, problems):
    page = open_page()
    page.goto(page.base + "/")
    page.fill("#email", PATIENT)
    page.fill("#password", "wrong-password")
    page.click("button[type=submit]")
    assert page.locator(".toast.danger, .error").first.is_visible()
    page.fill("#password", "demo1234")
    page.click("button[type=submit]")
    page.wait_for_url("**/dashboard")
    assert page.locator(".toast.success").is_visible()
    assert "Hello, Deniz" in page.locator("h1").inner_text()
    assert problems == []


def test_dashboard_numbers_count_up_to_their_value(open_page):
    page = open_page(DENTIST)
    expect(page.locator("[data-count]").first).to_have_text("3", timeout=4000)  # climbs from 0 to today's three
    expect(page.locator("[data-count]").nth(1)).to_have_text("2")  # upcoming: two for this dentist in the demo data
    assert page.get_by_role("heading", name="Today's schedule").is_visible()
    assert page.locator(".row").count() == 3


@pytest.mark.parametrize("start", ["light", "dark"])
def test_theme_toggle_switches_and_is_remembered(open_page, start):
    page = open_page(PATIENT, theme=start)
    other = "dark" if start == "light" else "light"
    assert page.evaluate("document.documentElement.dataset.theme") == start
    page.locator(".sidebar [data-theme-toggle]").click()
    assert page.evaluate("document.documentElement.dataset.theme") == other
    page.reload()
    assert page.evaluate("document.documentElement.dataset.theme") == other


def test_cards_and_sidebar_are_frosted_glass(open_page):
    page = open_page(DENTIST)
    for selector in (".sidebar", ".card"):
        blur = page.evaluate("(s) => getComputedStyle(document.querySelector(s)).backdropFilter", selector)
        assert "blur" in blur, f"{selector} lost its glass effect"
    assert page.evaluate("getComputedStyle(document.body, '::before').position") == "fixed"


def test_mobile_menu_opens_and_closes(open_page):
    page = open_page(PATIENT, mobile=True)
    sidebar = page.locator("#sidebar")
    assert page.evaluate("document.getElementById('sidebar').getBoundingClientRect().right") <= 0
    page.locator("[data-menu-toggle]").click()
    page.wait_for_timeout(500)
    assert page.evaluate("document.getElementById('sidebar').getBoundingClientRect().left") >= 0
    assert page.locator(".scrim").count() == 1
    page.keyboard.press("Escape")
    page.wait_for_timeout(500)
    assert page.locator(".scrim").count() == 0
    assert sidebar.bounding_box()["x"] + sidebar.bounding_box()["width"] <= 0


def test_a_patient_can_book_an_appointment(open_page, problems):
    page = open_page(PATIENT_FREE)
    page.goto(page.base + "/appointments/book")
    page.locator(".choice", has_text="Nora Stone").click()
    page.locator(".hours .choice", has_text="16:00").click()
    page.get_by_role("button", name="Book appointment").click()
    page.wait_for_url(re.compile(r".*/appointments$"))
    assert "booked" in page.locator(".toast").inner_text()
    assert "Nora Stone" in page.locator("main").inner_text()
    assert "16:00" in page.locator("main").inner_text()
    # one upcoming appointment at a time: the booking page now sends her back.
    page.goto(page.base + "/appointments/book")
    page.wait_for_url(re.compile(r".*/appointments$"))
    assert problems == []


def test_removing_a_chronic_disease_asks_first(open_page):
    page = open_page(PATIENT)
    page.goto(page.base + "/profile/")
    chip = page.locator(".chip", has_text="asthma")
    chip.get_by_role("button").click()
    dialog = page.locator("#confirm-dialog")
    assert dialog.is_visible() and "asthma" in dialog.inner_text()
    dialog.get_by_role("button", name="Cancel").click()
    assert not dialog.is_visible() and chip.is_visible()
    chip.get_by_role("button").click()
    dialog.get_by_role("button", name="Yes, continue").click()
    page.wait_for_load_state()
    assert page.locator(".chip", has_text="asthma").count() == 0


@pytest.mark.parametrize("mobile", [False, True])
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_main_pages_fit_the_screen_without_errors(open_page, problems, mobile, theme):
    page = open_page(DENTIST, mobile=mobile, theme=theme)
    for path in ("/dashboard", "/dentist/appointments/today", "/dentist/appointments/upcoming", "/dentist/treatments", "/dentist/holidays", "/dentist/statistics", "/profile/"):
        page.goto(page.base + path)
        page.wait_for_timeout(300)
        overflow = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert overflow <= 0, f"{path} is {overflow}px too wide (mobile={mobile})"
    assert problems == []


def test_unknown_page_shows_the_friendly_error(open_page):
    page = open_page()
    page.goto(page.base + "/no-such-page")
    assert "404" in page.locator(".code").inner_text()
