"""Проверки собранного index.html в настоящем браузере.

    pip install pytest playwright && playwright install chromium
    pytest tests

CHROME=/usr/bin/google-chrome — взять установленный Chrome вместо скачанного Chromium.
"""
import os
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

URL = (Path(__file__).parent.parent / "index.html").resolve().as_uri()
TABS = ("route dict cards drill arch patterns fixes tools llmops ai gof "
        "bugs cases tests project interview").split()
SIZES = [(390, 844), (1280, 800)]


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        exe = os.environ.get("CHROME")
        b = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        yield b
        b.close()


@pytest.fixture(params=SIZES, ids=lambda s: f"{s[0]}px")
def page(browser, request):
    w, h = request.param
    pg = browser.new_page(viewport={"width": w, "height": h})
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.goto(URL)
    pg.wait_for_timeout(500)
    yield pg
    pg.close()


def test_every_tab_opens_without_errors_or_side_scroll(page):
    width = page.viewport_size["width"]
    for tab in TABS:
        page.goto(f"{URL}#{tab}")
        page.wait_for_timeout(150)
        assert not page.locator(f"#tab-{tab}").is_hidden(), f"вкладка {tab} не открылась"
        scroll = page.evaluate("document.documentElement.scrollWidth")
        assert scroll <= width, f"{tab}: горизонтальная прокрутка {scroll}px"
    assert page.errors == []


def test_search_finds_and_opens_result(page):
    page.fill("#q", "N+1")
    page.wait_for_timeout(200)
    page.click("#qres button")
    page.wait_for_timeout(300)
    assert page.evaluate("location.hash") != ""
    assert page.errors == []


def test_dictionary_dialog_and_compare(page):
    page.goto(f"{URL}#dict")
    page.wait_for_timeout(300)
    page.click(".dttl >> nth=0")
    assert page.evaluate("document.getElementById('dlg').open")
    page.click("#dlg-body .dcmpb")
    assert not page.evaluate("document.getElementById('dlg').open"), "окно не закрылось после «Сравнить»"
    assert page.is_visible("#dtray")
    assert page.errors == []


def test_theme_toggle_is_remembered(page):
    page.click("#theme")
    first = page.evaluate("document.documentElement.dataset.theme")
    page.reload()
    page.wait_for_timeout(300)
    assert page.evaluate("document.documentElement.dataset.theme") == first


def test_drill_shop_chain_runs_in_order(page):
    page.goto(f"{URL}#drill")
    page.wait_for_timeout(300)
    page.click("[data-drchain]")
    assert "1 из 7" in page.inner_text("#dr-box .cdn") or "1/7" in page.inner_text("#dr-box .cdn")
    assert page.errors == []
