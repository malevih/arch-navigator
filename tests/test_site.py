"""Проверки собранных страниц (ru, en, uk) в настоящем браузере.

    pip install pytest playwright && playwright install chromium
    pytest tests

CHROME=/usr/bin/google-chrome — взять установленный Chrome вместо скачанного Chromium.
"""
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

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


def test_drill_question_leads_to_the_topic_answer(page, url, lang):
    page.goto(f"{url}#drill")
    page.wait_for_timeout(300)
    for button in page.locator("[data-drc]").all():
        if button.get_attribute("data-drc") != "pay":
            button.click()
    page.click('[data-drm="1"]')
    page.click("#dr-done")
    link = page.locator('#dr-box a[href^="#catalog/"]').first
    href = link.get_attribute("href")
    assert link.inner_text().endswith("?")
    link.click()
    page.wait_for_function("h => location.hash === h", arg=href)
    page.locator(f'#tl-{href.split("/")[1]}--{href.split("/")[2]}').wait_for(state="visible")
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
    files = [PAGES[lang], *sorted((PAGES[lang].parent / "lessons").glob("*.js"))]
    text = "\n".join(p.read_text(encoding="utf-8") for p in files)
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


def coverage_fixture(projects):
    import json
    g = json.loads((ROOT / "src/data/knowledge-graph.json").read_text())
    b = json.loads((ROOT / "src/data/business-catalog.json").read_text())
    domain = {t["id"]: t["domain"] for t in g["topics"]}
    return f'{len({domain[l["topic"]] for l in g["projectLinks"] if l["project"] in projects})}/{len(b["domains"])}'

def test_catalog_filters_selection_and_coverage(page, url):
    page.goto(f"{url}#catalog")
    assert page.locator(".bc-card").count() == 32
    page.locator('[data-bc-cat="finance"]').click()
    assert page.locator(".bc-card").count() == 5
    page.locator('[data-bc-select="bank"]').click()
    assert page.locator("[data-bc-coverage]").inner_text() == coverage_fixture(["bank"])
    page.locator('[data-bc-cat="media"]').click()
    page.locator('[data-bc-select="vod"]').click()
    assert page.locator("[data-bc-coverage]").inner_text() == coverage_fixture(["bank", "vod"])
    page.locator("#bc-tabs [data-bc-cat='selected']").click()
    assert page.locator(".bc-card").count() == 2
    assert page.locator(".bc-domain-grid [data-bc-domain='storage'] b").inner_text() == "1"
    page.locator(".bc-domain-grid [data-bc-domain='privacy']").click()
    assert page.locator(".bc-card").count() == 1
    assert page.locator("#bc-bank").is_visible()
    page.reload()
    page.locator("#bc-tabs [data-bc-cat='selected']").click()
    assert page.locator(".bc-card").count() == 2
    page.locator('[data-bc-select="bank"]').click()
    assert page.locator("[data-bc-coverage]").inner_text() == coverage_fixture(["vod"])
    assert page.locator(".bc-card").count() == 1
    page.on("dialog", lambda dlg: dlg.accept())
    page.locator("[data-bc-reset]").click()
    assert page.locator(".bc-card").count() == 0
    assert page.locator("[data-bc-coverage]").inner_text() == coverage_fixture([])
    assert page.errors == []


def test_catalog_search_links_and_local_state_validation(page, url):
    page.goto(f"{url}#catalog")
    page.evaluate("""localStorage.setItem('archnav-catalog-v1', JSON.stringify({
       version:1, selected:['not-a-project','bank','bank','<img>']
    }))""")
    page.reload()
    assert page.locator("[data-bc-coverage]").inner_text() == coverage_fixture(["bank"])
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


def graph_fixture():
    import json
    return json.loads((ROOT / "src/data/knowledge-graph.json").read_text())


def graph_scope(graph, projects):
    direct = {l["topic"] for l in graph["projectLinks"] if l["project"] in projects}
    all_topics = set(direct)
    while True:
        expanded = all_topics | {e["source"] for e in graph["edges"] if e["type"] == "prerequisite" and e["target"] in all_topics}
        if expanded == all_topics:
            return direct, all_topics
        all_topics = expanded


def test_knowledge_graph_project_scope_prerequisites_and_filters(page, url):
    graph = graph_fixture()
    direct, all_topics = graph_scope(graph, ["bank"])
    page.goto(f"{url}#catalog")
    page.locator('[data-bc-cat="finance"]').click()
    page.locator('#bc-bank [data-kg-scope="bank"]').click()
    assert page.locator("#kg-scope").input_value() == "bank"
    assert page.locator("#kg-list > button").count() == len(all_topics)
    order = page.locator("#kg-list > button").evaluate_all("(els) => els.map(x=>x.dataset.kgTopic)")
    assert set(order) == all_topics
    for e in graph["edges"]:
        if e["type"] == "prerequisite" and e["target"] in all_topics:
            assert order.index(e["source"]) < order.index(e["target"])
    page.locator("#kg-direct").check()
    assert page.locator("#kg-list > button").count() == len(direct)
    page.locator("#kg-ledger").click()
    if page.viewport_size["width"] < 800:
        assert page.evaluate("document.querySelector('#kg-detail').getBoundingClientRect().top >= document.querySelector('.snav').getBoundingClientRect().bottom - 2")
    assert page.locator('#kg-detail [data-kg-topic="transactions"]').is_visible()
    assert page.locator('#kg-detail [data-kg-project="bank"]').is_visible()
    page.locator('#kg-detail [data-kg-topic="transactions"]').click()
    assert not page.locator("#kg-direct").is_checked()
    assert page.locator("#kg-transactions").get_attribute("aria-current") == "true"
    assert page.locator("#kg-scope").input_value() == "bank"
    page.locator("#kg-domain").select_option("consistency")
    assert page.locator("#kg-list > button").count() > 0
    page.fill("#kg-query", "ACID")
    assert page.locator("#kg-transactions").count() == 1
    assert page.evaluate("document.documentElement.scrollWidth") <= page.viewport_size["width"]
    assert page.errors == []


def test_knowledge_selected_union_global_search_and_reference(page, url):
    graph = graph_fixture()
    direct, all_topics = graph_scope(graph, ["bank","vod"])
    page.goto(f"{url}#catalog")
    page.locator('[data-bc-cat="finance"]').click()
    page.locator('[data-bc-select="bank"]').click()
    page.locator('[data-bc-cat="media"]').click()
    page.locator('[data-bc-select="vod"]').click()
    page.locator("#bc-tabs [data-bc-cat='selected']").click()
    page.locator('#bc-coverage [data-kg-scope="selected"]').click()
    assert page.locator("#kg-scope").input_value() == "selected"
    assert page.locator("#kg-list > button").count() == len(all_topics)
    page.locator("#kg-direct").check()
    assert page.locator("#kg-list > button").count() == len(direct)
    page.locator("#kg-scope").select_option("all")
    page.locator("#kg-direct").uncheck()
    assert page.locator("#kg-list > button").count() == len(graph["topics"])
    # All existing section/lesson anchors are real.
    refs = sorted({r for t in graph["topics"] for r in t["references"]})
    assert page.evaluate("(ids) => ids.every(id => !!document.getElementById(id))", refs)
    page.fill("#q", "CRDT")
    page.locator('#qres button[data-go-id="kg-crdt-ot"]').click()
    assert page.locator("#kg-crdt-ot").get_attribute("aria-current") == "true"
    page.locator("#kg-detail .kg-ref a").first.click()
    page.locator("#tab-dict").wait_for(state="visible")
    assert page.errors == []

def test_knowledge_foundations_and_learning_resources(page, url):
    graph = graph_fixture()
    by_id = {t["id"]: t for t in graph["topics"]}
    foundation = {t["id"] for t in graph["topics"] if t["level"] == "foundation"}
    page.goto(f"{url}#catalog")
    page.locator("[data-kg-foundations]").click()
    assert page.locator("#kg-scope").input_value() == "all"
    assert page.locator("#kg-level").input_value() == "foundation"
    assert set(page.locator("#kg-list > button").evaluate_all("(els)=>els.map(e=>e.dataset.kgTopic)")) == foundation
    page.locator("#kg-data-representation").click()
    assert page.locator("#kg-detail .kg-outcome p").inner_text().strip()
    page.locator("#kg-detail .kg-resources summary").click()
    expected_urls = {s["url"] for s in graph["sources"] if s["id"] in by_id["data-representation"]["sourceIds"]}
    assert set(page.locator("#kg-detail .kg-resources a").evaluate_all("(els)=>els.map(e=>e.getAttribute('href'))")) == expected_urls
    assert page.locator("#kg-detail .kg-resources a").first.is_visible()
    assert page.locator("#kg-detail .kg-resources a").first.get_attribute("rel") == "noopener noreferrer"
    assert not page.locator("#kg-detail .kg-ref").count(), "no fake internal reading links"
    page.locator("#kg-level").select_option("")
    order = page.locator("#kg-list > button").evaluate_all("(els)=>els.map(e=>e.dataset.kgTopic)")
    assert order[:len(foundation)] == graph["foundationOrder"]
    assert page.evaluate("document.documentElement.scrollWidth") <= page.viewport_size["width"]
    assert page.errors == []

def test_all_project_topic_scopes(page, url):
    import json
    graph = graph_fixture()
    projects = json.loads((ROOT / "src/data/business-catalog.json").read_text())["projects"]
    page.goto(f"{url}#catalog")
    page.locator("[data-kg-foundations]").click()
    page.locator("#kg-level").select_option("")
    for p in projects:
        pid = p["id"]
        direct, all_topics = graph_scope(graph, [pid])
        page.locator("#kg-scope").select_option(pid)
        ids = page.locator("#kg-list > button").evaluate_all("(els)=>els.map(e=>e.dataset.kgTopic)")
        assert set(ids) == all_topics, pid
        for e in graph["edges"]:
            if e["type"] == "prerequisite" and e["target"] in all_topics:
                assert ids.index(e["source"]) < ids.index(e["target"]), (pid, e)
        page.locator("#kg-direct").check()
        assert set(page.locator("#kg-list > button").evaluate_all("(els)=>els.map(e=>e.dataset.kgTopic)")) == direct, pid
        page.locator("#kg-direct").uncheck()
    assert page.errors == []


def test_bank_pilot_self_review_deep_link_storage_and_export(page, url):
    import json
    page.goto(f"{url}#learning/bank/money")
    assert page.locator("#bp-root").is_visible()
    assert page.locator("#lp-root").is_hidden()
    assert page.locator("[data-bp-score]").inner_text() == "0/36"
    prompt = page.locator("#bp-q-money-0")
    assert prompt.locator("[data-bp-reveal]").is_disabled()
    assert prompt.locator(".bp-answer").count() == 0
    prompt.locator("textarea").fill("First explanation")
    prompt.locator("[data-bp-reveal]").click()
    assert prompt.locator(".bp-answer").is_visible()
    prompt.locator('[data-rating="partial"]').click()
    assert page.locator("[data-bp-score]").inner_text() == "1/36"
    page.locator("#bp-feedback-type").select_option("shallow")
    page.locator("#bp-feedback-note").fill("Explain precision more")
    page.reload()
    assert page.locator("[data-bp-score]").inner_text() == "1/36"
    assert page.locator("#bp-feedback-note").input_value() == "Explain precision more"
    assert prompt.locator("textarea").input_value() == "First explanation"
    prompt.locator("textarea").fill("Edited explanation")
    assert prompt.locator(".bp-answer").count() == 0
    assert page.locator("[data-bp-score]").inner_text() == "0/36"
    prompt.locator("[data-bp-reveal]").click()
    prompt.locator('[data-rating="clear"]').click()
    with page.expect_download() as info:
        page.locator("#bp-summary [data-bp-export]").click()
    export = json.loads(Path(info.value.path()).read_text())
    first = export["lessons"][0]
    assert first["questions"][0]["first"] == "First explanation"
    assert first["questions"][0]["draft"] == "Edited explanation"
    assert first["questions"][0]["rating"] == "clear"
    assert first["feedback"]["kind"] == "shallow"
    page.locator('[data-pilot="audio"]').click()
    assert page.locator("#lp-root").is_visible()
    assert page.locator("[data-lp-score]").inner_text() == "0/22"
    page.locator('[data-pilot="bank"]').click()
    assert page.locator("[data-bp-score]").inner_text() == "1/36"
    assert page.errors == []


def test_bank_pilot_graph_roundtrip_and_responsive_lessons(page, url):
    import json
    pilot = json.loads((ROOT / "src/data/bank-pilot.json").read_text())
    page.goto(f"{url}#catalog")
    page.locator("#bc-bank [data-go-id='bp-start']").click()
    assert page.locator("#bp-root").is_visible()
    for lesson in pilot["lessons"]:
        page.locator("#bp-map [data-bp-open='" + lesson["id"] + "']").click()
        assert page.locator("#bp-lesson .bp-question").count() == len(lesson["questions"])
        assert page.locator("#bp-lesson .bp-failures li").count() == len(lesson.get("failures", []))
        levels = page.locator("#bp-lesson .bp-qheader .lbl").all_inner_texts()
        order = ["understand", "explore", "engineer"]
        assert [order.index(x.lower()) for x in levels] == sorted(order.index(x.lower()) for x in levels)
        assert page.evaluate("document.documentElement.scrollWidth") <= page.viewport_size["width"]
        page.locator(".bp-links").evaluate("(e) => e.open = true")
        links = page.locator(".bp-links a[data-go-tab='catalog']")
        assert links.count() == len(lesson["topics"])
        topic = lesson["topics"][0]["id"]
        links.first.click()
        assert page.locator("#tab-catalog").is_visible()
        assert page.locator("#kg-" + topic).get_attribute("aria-current") == "true"
        page.locator("#kg-detail [data-go-id='bp-" + lesson["id"] + "']").click()
        assert page.locator("#bp-map [data-bp-open='" + lesson["id"] + "']").get_attribute("aria-current") == "step"
        assert page.url.endswith("#learning/bank/" + lesson["id"])
    assert page.errors == []


def test_bank_pilot_rejects_invalid_storage_and_escapes_answers(page, url):
    page.goto(f"{url}#learning/bank")
    page.evaluate("""localStorage.setItem('archnav-bank-pilot-v1', JSON.stringify({
        version:1, selected:'no-such-topic', answers:{'money-0': {
          draft:'</textarea><img src=x onerror=alert(1)>', first:'', revealed:true, rating:'clear'
        }, 'fake-0': {draft:'fake', first:'fake', revealed:true, rating:'clear'}},
        feedback:{money:{kind:'fake',note:'</textarea><img src=x>'}}
    }))""")
    page.reload()
    assert page.locator("#bp-q-money-0 textarea").input_value().startswith("</textarea>")
    assert page.locator("#bp-root img").count() == 0
    assert page.locator("#bp-q-money-0 .bp-answer").count() == 0
    assert page.locator("[data-bp-score]").inner_text() == "0/36"
    assert page.locator("#bp-feedback-type").input_value() == ""
    assert page.errors == []


def test_question_first_lessons_and_direct_links(page, url):
    import json
    lessons = json.loads((ROOT / "src/data/topic-lessons.json").read_text())["lessons"]
    page.goto(f"{url}#learning/bank/money")
    links = page.locator("#bp-lesson .tl-route-topics a")
    assert links.count() == 3
    links.first.click()
    assert page.locator("#kg-detail .tl-lesson").is_visible()
    for lesson in lessons:
        tid = lesson["topicId"]
        page.goto(f"{url}#catalog/{tid}")
        qs = [q for g in lesson["groups"] for q in g["questions"]]
        page.locator(f"#tl-{tid}--{qs[0]['id']}").wait_for(state="visible")
        assert page.locator("#kg-detail .tl-question").count() == len(qs)
        assert page.locator("#kg-detail .tl-question[open]").count() == 2
        assert page.locator("#kg-detail .tl-question .tl-answer p").first.is_visible()
        assert page.locator("#kg-detail .tl-check").count() == len(lesson["checks"])
        assert page.locator("#kg-detail .tl-readings a").count() == len(lesson["readings"])
        page.locator("[data-tl-toggle]").click()
        assert page.locator("#kg-detail .tl-question[open]").count() == len(qs)
        assert page.evaluate("document.documentElement.scrollWidth") <= page.viewport_size["width"]
        page.locator("[data-tl-toggle]").click()
        assert page.locator("#kg-detail .tl-question[open]").count() == 0
    page.goto(f"{url}#dict")
    direct = page.locator("#dict-lesson-links [data-go-id='kg-data-representation--byte']")
    assert direct.is_visible()
    page.fill("#dict-q", direct.inner_text())
    assert direct.is_visible()
    direct.click()
    assert page.url.endswith("#catalog/data-representation/byte")
    page.reload()
    q = page.locator("#tl-data-representation--byte")
    assert q.get_attribute("open") is not None and q.is_visible()
    page.goto(f"{url}#catalog/agents/guard")
    guard = page.locator("#tl-agents--guard")
    guard.wait_for(state="visible")
    assert guard.get_attribute("open") is not None
    assert not page.locator("#kg-detail .tl-unavailable").count()
    assert page.errors == []


def test_money_lab_request_response(page, url):
    import json
    for fragment, selector in [("#learning/bank/money", "#bp-lesson"), ("#catalog/money", "#kg-detail")]:
        page.goto(f"{url}{fragment}")
        f = page.locator(f"{selector} [data-money-lab]")
        f.wait_for(state="visible")
        for amount, currency, expected in [
            ("30.00", "EUR", {"ok": True, "amount_minor": 3000, "currency": "EUR"}),
            ("10.005", "EUR", {"ok": False, "error": "invalid_scale"}),
            ("12.50", "JPY", {"ok": False, "error": "invalid_scale"}),
            ("1.234", "KWD", {"ok": True, "amount_minor": 1234, "currency": "KWD"}),
            ("0", "EUR", {"ok": False, "error": "non_positive"}),
        ]:
            f.locator("input[name=amount]").fill(amount)
            f.locator("select[name=currency]").select_option(currency)
            f.locator("button[type=submit]").click()
            assert json.loads(f.locator("[data-money-request]").inner_text()) == {"amount": amount, "currency": currency}
            assert json.loads(f.locator("[data-money-response]").inner_text()) == expected
        assert page.evaluate("document.documentElement.scrollWidth") <= page.viewport_size["width"]
    assert page.errors == []


def test_runtime_lab_two_instances_and_restart(page, url):
    page.goto(f"{url}#learning/bank/runtime")
    lab = page.locator("#bp-lesson [data-runtime-lab]")
    assert lab.is_visible()
    def action(name):
        return lab.locator(f'[data-runtime-action="{name}"]')
    def value(key):
        return lab.locator(f'[data-runtime-state="{key}"]').inner_text()
    assert page.locator("#bp-lesson .tl-route-topics a").count() == 4
    assert action("commit").is_disabled()
    action("prepare").click()
    assert value("a") == "prepared" and value("b") == "—" and value("db") == "—"
    action("query-b").click()
    assert value("b") == "not_found"
    action("restart-a").click()
    assert value("a") == "—" and value("db") == "—"
    assert action("commit").is_disabled()
    action("query-b").click()
    assert value("b") == "not_found"
    action("reset").click()
    assert all(value(k) == "—" for k in ["a", "b", "db"])
    action("prepare").click()
    action("commit").click()
    assert value("db") == "posted" and value("b") == "—"
    action("restart-a").click()
    assert value("a") == "—" and value("db") == "posted"
    assert action("prepare").is_disabled() and action("commit").is_disabled()
    action("query-b").click()
    assert value("b") == "posted"
    assert page.evaluate("document.documentElement.scrollWidth") <= page.viewport_size["width"]
    assert page.errors == []
    page.goto(f"{url}#catalog/process/instances")
    page.locator("#kg-detail .tl-practice-link a").click()
    assert page.url.endswith("#learning/bank/runtime")
    page.locator("#bp-lesson [data-runtime-lab]").wait_for(state="visible")
    assert page.errors == []


def test_ledger_lab_post_reject_and_reverse(page, url):
    page.goto(f"{url}#learning/bank/ledger")
    lab = page.locator("#bp-lesson [data-ledger-lab]")
    assert lab.is_visible()
    def action(name):
        return lab.locator(f'[data-ledger-action="{name}"]')
    def status(name):
        return lab.locator(f'[data-ledger-status="{name}"]').inner_text()
    def balance(account):
        return lab.locator(f'[data-ledger-balance="{account}"]').inner_text()
    postings = lab.locator("[data-ledger-postings]")
    amount = lab.locator("[name=ledger-amount]")
    assert page.locator("#bp-lesson .tl-route-topics a").count() == 3
    assert action("post").is_disabled()
    action("create").click()
    assert status("t1") == "pending" and postings.inner_text() == "—"
    assert balance("A") == "10000" and balance("B") == "2000"
    action("post").click()
    assert status("t1") == "posted" and balance("A") == "7000" and balance("B") == "5000"
    before = postings.inner_text()
    assert action("post").is_disabled() and action("reject").is_disabled()
    action("reverse").click()
    assert status("t1") == status("t2") == "posted"
    assert postings.inner_text().startswith(before) and len(postings.inner_text().splitlines()) == 4
    assert balance("A") == "10000" and balance("B") == "2000"
    assert lab.locator("[data-ledger-sums]").inner_text() == "T1: 0\nT2: 0"
    assert action("reverse").is_disabled()
    action("reset").click()
    amount.fill("15000")
    action("create").click()
    action("post").click()
    assert status("t1") == "rejected" and postings.inner_text() == "—"
    assert balance("A") == "10000" and balance("B") == "2000"
    assert page.evaluate("document.documentElement.scrollWidth") <= page.viewport_size["width"]
    page.goto(f"{url}#catalog/ledger/correction")
    page.locator("#kg-detail .tl-practice-link a").click()
    assert page.url.endswith("#learning/bank/ledger")
    page.locator("#bp-lesson [data-ledger-lab]").wait_for(state="visible")
    assert page.errors == []


def test_dictionary_canonical_links_and_return(page, url):
    page.goto(f"{url}#dict")
    item = page.locator("#d-db-4")
    assert item.locator(".tl-dict-canonical a[data-go-id='kg-transactions--acid']").is_visible()
    item.locator(".dttl").click()
    link = page.locator("#dlg-body .tl-dict-canonical a[data-go-id='kg-transactions--acid']")
    assert link.is_visible()
    link.click()
    assert page.url.endswith("#catalog/transactions/acid")
    assert page.locator("#tl-transactions--acid").get_attribute("open") is not None
    page.locator("#kg-detail .tl-dict-backref a[data-go-id='d-db-4']").click()
    assert page.locator("#d-db-4").is_visible()
    assert page.locator("#d-db-15 .tl-dict-canonical a[data-go-id='kg-isolation']").is_visible()
    assert page.locator("#d-db-15 .tl-dict-canonical small").count() == 0
    # Из прежней карточки доступен разбор, а из новой — точный вопрос.
    assert page.locator("#d-agent-0 .tl-dict-canonical a[data-go-id='kg-agents']").is_visible()
    assert page.locator("#d-agent-0 .tl-dict-canonical small").count() == 0
    page.locator("#d-agent-13 .tl-dict-canonical a[data-go-id='kg-agents--budget']").click()
    assert page.url.endswith("#catalog/agents/budget")
    assert page.locator("#tl-agents--budget").get_attribute("open") is not None
    page.locator("#kg-detail .tl-dict-backref a[data-go-id='d-agent-13']").click()
    assert page.locator("#d-agent-13").is_visible()
    page.goto(f"{url}#learning/bank/transaction")
    practice = page.locator("#bp-lesson a[href$='examples/bank_transaction.py']")
    assert practice.is_visible()
    assert page.locator("#bp-lesson .tl-route-topics a").count() == 3
    assert page.evaluate("document.documentElement.scrollWidth") <= page.viewport_size["width"]
    assert page.errors == []


def test_expanded_dictionary_topic_link(page, url):
    page.goto(f"{url}#dict")
    item = page.locator("#d-net-3")
    link = item.locator(".tl-dict-canonical a[data-go-id='kg-dns--what']")
    assert link.is_visible()
    assert item.locator(".tl-dict-canonical small").count() == 0
    link.click()
    assert page.url.endswith("#catalog/dns/what")
    page.locator("#kg-detail .tl-dict-backref a[data-go-id='d-net-3']").click()
    assert page.locator("#d-net-3").is_visible()
    assert page.errors == []


def test_dictionary_transport_and_migration(page, url):
    page.goto(f"{url}#dict")
    for term, tokens, targets in [
        ("d-net-8", ["HTTP/3", "QUIC", "UDP", "TCP"], ["d-net-5"]),
        ("d-db-8", ["full_name", "name"], ["d-migr-2", "d-migr-3"]),
    ]:
        card = page.locator(f"#{term}")
        card.wait_for(state="visible")
        assert all(token in card.inner_text() for token in tokens)
        for target in targets:
            card.locator(".dttl").click()
            page.locator(f"#dlg-body .dlink[data-dopen='{target}']").click()
            assert page.locator(f"#dlg-body .dlink[data-dopen='{term}']").is_visible()
            page.keyboard.press("Escape")
    assert page.errors == []


def test_dictionary_practice_reveals_solution_separately(page, url):
    page.goto(f"{url}#dict")
    for term, clue, answer in [
        ("d-base-13", "125", "3000 / 20 = 150"),
        ("d-agent-10", "answer", "text"),
    ]:
        for selector in [f"#{term}", "#dlg-body"]:
            if selector == "#dlg-body":
                page.locator(f"#{term} .dttl").click()
            task = page.locator(f"{selector} .dpractice")
            task.locator(":scope > summary").click()
            assert clue in task.locator(":scope > p").inner_text()
            solution = task.locator("details p")
            assert not solution.is_visible()
            task.locator("details summary").click()
            assert solution.is_visible() and answer in solution.inner_text()
            if selector == "#dlg-body":
                page.keyboard.press("Escape")
    assert page.errors == []


@pytest.fixture(scope="session")
def site():
    # file:// Playwright перехватить не может, для обрыва связи нужен сервер
    handler = partial(SimpleHTTPRequestHandler, directory=ROOT)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        yield f"http://127.0.0.1:{server.server_port}/"
        server.shutdown()


def test_lesson_texts_load_on_demand(page, site, lang):
    url = site + PAGES[lang].relative_to(ROOT).as_posix()
    lesson = page.locator("#kg-detail .tl-lesson")
    loaded = []
    page.on("request", lambda r: loaded.append(r.url) if "/lessons/" in r.url else None)
    page.goto(f"{url}#dict")
    page.wait_for_timeout(300)
    assert loaded == [], "до открытия темы тексты не нужны"
    # связь пропала: видно, что случилось, и повтор работает
    page.route("**/lessons/*.js*", lambda r: r.abort())
    page.goto(f"{url}#catalog/dns/what")
    lesson.locator("[role=alert]").wait_for()
    page.unroute("**/lessons/*.js*")
    lesson.locator("[data-tl-retry]").click()
    page.locator("#tl-dns--what").wait_for()
    assert {u.split("/")[-1].split("?")[0] for u in loaded} == {"dns.js"}
    assert page.errors == []


def test_search_covers_lesson_answers(page, url):
    import json
    title = {}
    for lesson in json.loads((ROOT / "src/data/topic-lessons.json").read_text())["lessons"]:
        for q in (q for g in lesson["groups"] for q in g["questions"]):
            title[f"kg-{lesson['topicId']}--{q['id']}"] = q
    # слово есть только в ответе, в вопросе его нет
    target = "kg-authn--passkey"
    word = "WebAuthn"
    assert word in title[target]["answer"] and word not in title[target]["question"]
    page.fill("#q", word)
    page.locator(f"#qres button[data-go-id='{target}']").click()
    page.locator("#tl-authn--passkey").wait_for()
    assert page.locator("#tl-authn--passkey").get_attribute("open") is not None
    assert page.errors == []


def test_product_answer_opens_and_links_to_topics(page, url):
    page.goto(f"{url}#catalog")
    page.locator("#bc-payments [data-go-id='pa-payments']").click()
    assert page.url.endswith("#catalog/product-payments")
    page.reload()
    answer = page.locator("#pa-payments")
    answer.wait_for(state="visible")
    assert page.evaluate("document.documentElement.scrollWidth") <= page.viewport_size["width"]
    answer.locator(".pa-steps a[data-go-id='kg-timeouts--provider']").click()
    page.locator("#tl-timeouts--provider").wait_for(state="visible")
    assert answer.is_hidden()
    page.locator("#kg-detail [data-kg-project='payments']").click()
    assert page.locator("#bc-payments").is_visible()
    page.locator("#bc-payments [data-go-id='pa-payments']").click()
    answer.locator("[data-kg-project='payments']").click()
    assert page.locator("#bc-payments").is_visible() and answer.is_hidden()
    assert page.errors == []


def test_dictionary_card_shows_synonym_and_is_found_by_it(page, lang, url):
    card, word = {"ru": ("d-db-28", "резервная копия"), "en": ("d-db-17", "follower"), "uk": ("d-db-28", "резервна копія")}[lang]
    page.goto(f"{url}#dict")
    page.fill("#dict-q", word)
    assert page.locator(f"#{card}").is_visible()
    assert word in page.locator(f"#{card}").inner_text()
    page.locator(f"#{card} .dttl").click()
    assert word in page.locator("#dlg-body").inner_text()


def test_review_mixes_decks_and_opens_a_topic_task(page):
    base = page.url.split("#")[0]
    page.goto(f"{base}#cards")
    page.reload()
    page.wait_for_timeout(300)
    question = page.inner_text("#cd-card .cdask")
    page.click("#cd-reveal")
    page.wait_for_function("/[^…]$/.test(document.querySelector('#cd-card .cda').textContent)")
    answer = page.inner_text("#cd-card .cda")
    decks = []
    for _ in range(8):
        decks.append(page.inner_text("#cd-card .cdn").split("·")[0])
        page.keyboard.press(" ")
        page.keyboard.press("3")
    assert len(set(decks)) == 8, decks
    page.evaluate("localStorage.clear()")
    page.reload()
    page.wait_for_timeout(300)
    page.click("#cd-reveal")
    page.click("#cd-card .cdb .xl a")
    page.wait_for_selector(".tl-checks", state="attached")
    checks = page.evaluate("document.querySelector('.tl-checks').textContent")
    assert question in checks and answer in checks
    assert page.errors == []


def test_route_scheme_links_and_progress(page, url):
    page.goto(url + "#route")
    page.reload()
    page.wait_for_timeout(300)
    step = page.locator("#r-b9")
    step.locator("summary").click()
    # шаг называет, что нужно знать заранее, и туда можно перейти
    step.locator('[data-go-id="r-b3"]').click()
    assert page.locator("#r-b3").get_attribute("open") is not None
    page.locator('#r-b3 [data-rt="b3"]').check()
    page.locator('#r-b3 [data-go-id="bp-money"]').click()
    assert page.evaluate("location.hash") == "#learning/bank/money"
    page.goto(url + "#home")
    page.reload()
    page.wait_for_timeout(300)
    page.click("#hm-go")
    assert not page.locator("#tab-route").is_hidden()
    assert page.locator("#r-b3").get_attribute("open") is not None
    assert page.locator('[data-rt="b3"]').is_checked()
    assert "1/10" in page.locator("#rt-txt").inner_text()
    # уроки обработки аудио открываются из шага
    page.locator("#r-o1 summary").click()
    page.locator('#r-o1 [data-go-id="runtime"]').click()
    assert page.locator("#lp-runtime").get_attribute("aria-current") == "step"
    assert page.evaluate("document.documentElement.scrollWidth") <= page.viewport_size["width"]
    assert page.errors == []


def test_route_ignores_broken_saved_progress(page, url):
    page.evaluate("""localStorage.setItem("archnav-route-v2", '{"done":["nope",5],"last":"nope"}')""")
    page.goto(url + "#route")
    page.reload()
    assert page.locator("#rt-now").is_hidden()
    assert page.locator("[data-rt]:checked").count() == 0
    assert page.errors == []
