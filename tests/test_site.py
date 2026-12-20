"""Проверки собранных страниц (ru, en, uk) в настоящем браузере.

    pip install pytest playwright && playwright install chromium
    pytest tests

CHROME=/usr/bin/google-chrome — взять установленный Chrome вместо скачанного Chromium.
"""
import os
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).parent.parent
PAGES = {"ru": ROOT / "index.html", "en": ROOT / "en" / "index.html", "uk": ROOT / "uk" / "index.html"}
OF = {"ru": " из ", "en": " of ", "uk": " з "}
TABS = ("catalog learning route dict cards drill arch patterns fixes tools llmops ai gof "
        "bugs cases tests project interview").split()
SIZES = [(390, 844), (1280, 800)]


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        exe = os.environ.get("CHROME")
        b = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        yield b
        b.close()


@pytest.fixture(params=list(PAGES))
def lang(request):
    return request.param


@pytest.fixture
def url(lang):
    return PAGES[lang].resolve().as_uri()


@pytest.fixture(params=SIZES, ids=lambda s: f"{s[0]}px")
def page(browser, request, url):
    w, h = request.param
    pg = browser.new_page(viewport={"width": w, "height": h})
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.goto(url)
    pg.wait_for_timeout(500)
    yield pg
    pg.close()


def test_every_tab_opens_without_errors_or_side_scroll(page, url):
    width = page.viewport_size["width"]
    for tab in TABS:
        page.goto(f"{url}#{tab}")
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


def test_dictionary_dialog_and_compare(page, url):
    page.goto(f"{url}#dict")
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


@pytest.mark.parametrize("system,first", [("dark", "light"), ("light", "dark")])
def test_theme_flips_on_every_click(browser, url, system, first):
    pg = browser.new_page(color_scheme=system)
    pg.goto(url)
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.documentElement.dataset.theme") is None, "при первом заходе должна быть тема системы"
    pg.click("#theme")
    assert pg.evaluate("document.documentElement.dataset.theme") == first, "первое нажатие — противоположная системе"
    pg.click("#theme")
    assert pg.evaluate("document.documentElement.dataset.theme") == system, "второе нажатие — обратно"
    pg.close()


def test_drill_shop_chain_runs_in_order(page, url, lang):
    page.goto(f"{url}#drill")
    page.wait_for_timeout(300)
    page.click("[data-drchain]")
    assert f"1{OF[lang]}7" in page.inner_text("#dr-box .cdn") or "1/7" in page.inner_text("#dr-box .cdn")
    assert page.errors == []


def test_language_switcher_keeps_section(page, lang):
    page.goto(page.url.split("#")[0] + "#dict")
    page.wait_for_timeout(200)
    other = "en" if lang != "en" else "uk"
    page.click(f'.langs a[data-lang="{other}"]')
    page.wait_for_load_state()
    page.wait_for_timeout(300)
    assert page.url.endswith(f"/{other}/index.html#dict") or page.url.endswith(f"/{other}/#dict")
    assert page.evaluate("document.documentElement.lang").startswith(other)
    assert page.errors == []


def test_translations_have_no_russian_left(lang):
    if lang == "ru":
        return
    import re
    text = PAGES[lang].read_text(encoding="utf-8")
    left = re.findall(r".{0,30}[ыэъЫЭЪёЁ].{0,30}", text)
    if lang == "en":
        left += re.findall(r".{0,30}[А-Яа-яІіЇїЄєҐґ].{0,30}", text)
    assert left == [], left[:5]


def test_learning_path_feedback_and_persistence(page, url):
    page.goto(f"{url}#learning")
    page.locator('[data-lp-answer="runtime-basic"][data-option="b"]').click()
    assert page.locator("#lp-q-runtime-basic .lp-wrong").count() == 2
    assert page.locator("[data-lp-score]").inner_text() == "0/22"
    page.locator('[data-lp-retry="runtime-basic"]').click()
    page.locator('[data-lp-answer="runtime-basic"][data-option="a"]').click()
    page.locator('[data-lp-answer="runtime-special"][data-option="a"]').click()
    assert page.locator("[data-lp-score]").inner_text() == "2/22"
    page.fill("#lp-note", "CPU, RAM, disk, persisted status.")
    page.click("#lp-reveal")
    page.locator("[data-lp-check='0']").check()
    page.locator("[data-lp-check='1']").check()
    assert page.locator("#lp-runtime .lp-done").count() == 1
    page.reload()
    assert page.locator("[data-lp-score]").inner_text() == "2/22"
    assert page.locator("#lp-runtime .lp-done").count() == 1
    assert page.locator("#lp-note").input_value() == "CPU, RAM, disk, persisted status."
    page.fill("#lp-note", "Revised solution")
    assert page.locator("#lp-runtime .lp-done").count() == 0
    assert not page.locator("[data-lp-check='0']").is_checked()
    result = page.evaluate("JSON.parse(localStorage.getItem('archnav-learning-v1')).answers['runtime-basic']")
    assert result == {"first": "b", "last": "a", "attempts": 2}
    assert page.errors == []


def test_learning_graph_reference_roundtrip(page, url):
    import json
    data = json.loads((ROOT / "src/data/learning-path.json").read_text())
    page.goto(f"{url}#learning")
    for lesson in data["lessons"]:
        page.locator("#lp-" + lesson["id"]).click()
        graph = page.locator(".lp-graph")
        graph.evaluate("(e) => e.open = true")
        assert page.locator(".lp-ref a").count() == len(lesson["refs"])
        for req in lesson["requires"]:
            assert graph.locator('[data-lp-open="' + req["id"] + '"]').count() >= 1
        assert page.evaluate("document.documentElement.scrollWidth") <= page.viewport_size["width"]
    page.locator("#lp-queue").click()
    page.locator(".lp-graph").evaluate("(e) => e.open = true")
    ref = page.locator(".lp-ref a").first
    ref_id = ref.get_attribute("data-go-id")
    ref.click()
    page.locator(f'#{ref_id} [data-go-id="lp-queue"]').click()
    assert not page.locator("#tab-learning").is_hidden()
    assert page.locator("#lp-queue").get_attribute("aria-current") == "step"
    # Search a stable, locale-independent technical term.
    page.fill("#q", "VRAM")
    page.locator('#qres button[data-go-tab="learning"]').first.click()
    assert page.locator("#lp-gpu").get_attribute("aria-current") == "step"
    assert page.errors == []


def test_learning_path_invalid_storage_ignored(page, url):
    page.goto(f"{url}#learning")
    page.evaluate("""localStorage.setItem('archnav-learning-v1', JSON.stringify({
        version:1, selected:'no-such-id', answers:{'runtime-basic': {first:'bad',last:'a',attempts:-1}},
        notes:{runtime:'</textarea><img src=x onerror=alert(1)>'},
        reviews:{runtime:[-1,123,'0']}
    }))""")
    page.reload()
    assert page.locator("[data-lp-score]").inner_text() == "0/22"
    assert page.locator("#lp-runtime").get_attribute("aria-current") == "step"
    assert page.locator("#lp-note").input_value().startswith("</textarea>")
    assert page.locator("#lp-design img").count() == 0
    assert page.errors == []


def test_learning_no_inferred_chips_inside_navigation(page, url):
    page.goto(f"{url}#learning")
    page.wait_for_timeout(1600)
    assert page.locator(".lp-map .dterms, .lp-map button button").count() == 0
    assert page.errors == []


def test_catalog_filters_selection_and_coverage(page, url):
    page.goto(f"{url}#catalog")
    assert page.locator(".bc-card").count() == 32
    page.locator('[data-bc-cat="finance"]').click()
    assert page.locator(".bc-card").count() == 5
    page.locator('[data-bc-select="bank"]').click()
    assert page.locator("[data-bc-coverage]").inner_text() == "6/16"
    page.locator('[data-bc-cat="media"]').click()
    page.locator('[data-bc-select="vod"]').click()
    assert page.locator("[data-bc-coverage]").inner_text() == "11/16"
    page.locator("#bc-tabs [data-bc-cat='selected']").click()
    assert page.locator(".bc-card").count() == 2
    assert page.locator(".bc-domain-grid [data-bc-domain='storage'] b").inner_text() == "2"
    page.locator(".bc-domain-grid [data-bc-domain='privacy']").click()
    assert page.locator(".bc-card").count() == 1
    assert page.locator("#bc-bank").is_visible()
    page.reload()
    page.locator("#bc-tabs [data-bc-cat='selected']").click()
    assert page.locator(".bc-card").count() == 2
    page.locator('[data-bc-select="bank"]').click()
    assert page.locator("[data-bc-coverage]").inner_text() == "6/16"
    assert page.locator(".bc-card").count() == 1
    page.on("dialog", lambda dlg: dlg.accept())
    page.locator("[data-bc-reset]").click()
    assert page.locator(".bc-card").count() == 0
    assert page.locator("[data-bc-coverage]").inner_text() == "0/16"
    assert page.errors == []


def test_catalog_search_links_and_local_state_validation(page, url):
    page.goto(f"{url}#catalog")
    page.evaluate("""localStorage.setItem('archnav-catalog-v1', JSON.stringify({
       version:1, selected:['not-a-project','bank','bank','<img>']
    }))""")
    page.reload()
    assert page.locator("[data-bc-coverage]").inner_text() == "6/16"
    page.fill("#bc-search", "ledger")
    assert page.locator("#bc-bank").is_visible()
    page.locator("#bc-domain").select_option("realtime")
    assert page.locator("#bc-bank").count() == 0
    page.fill("#q", "ledger")
    page.locator('#qres button[data-go-id="bc-bank"]').click()
    assert page.locator("#bc-bank").is_visible()
    assert page.locator("#bc-tabs [data-bc-cat='finance']").get_attribute("aria-pressed") == "true"
    page.locator("[data-bc-cat='ai']").click()
    page.locator("#bc-inference .bc-ref a").click()
    page.locator("#tab-learning").wait_for(state="visible")
    assert page.errors == []
