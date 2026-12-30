"""Журнал проверок полон, а проверка ссылок отличает найденное место от пропавшего."""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_db  # noqa: E402
import check_sources  # noqa: E402
import checks  # noqa: E402

LOG = json.loads((ROOT / "docs/quality/checks.json").read_text(encoding="utf-8"))
TOPICS = checks.questions((ROOT / checks.LESSONS).read_text(encoding="utf-8"))


def test_log_names_real_topics_and_reports():
    for e in LOG:
        assert set(e["topics"]) <= set(TOPICS) and set(e["checked"]) <= set(checks.KINDS), e["report"]
        assert (ROOT / "docs/quality" / e["report"]).is_file(), e["report"]
    assert {t for e in LOG if "facts" in e["checked"] for t in e["topics"]} == set(TOPICS)


def test_changed_finds_new_and_edited_questions():
    assert checks.changed({"a": 1, "b": 1, "gone": 1}, {"a": 1, "b": 2, "c": 1}) == ["b", "c"]


def test_place_on_a_page():
    page = "<h2 id='setup'>Set&nbsp;up</h2><script>hidden</script><p>One <b>two</b>\n three, four</p>"
    has = lambda f: check_sources.has_place(page, f)
    assert has("setup") and has(":~:text=one%20two") and has("setup:~:text=Two,four")
    assert check_sources.has_place("<a name = 'x'>", "x")
    assert check_sources.similar("<h2 id=set-up>", "Setup") == ["set-up"]
    assert not has("gone") and not has(":~:text=hidden") and not has("setup:~:text=five")


def test_database_holds_every_question_and_drops_stale_dates():
    now = {t: dict(q) for t, q in TOPICS.items()}
    now["money"] = {qid: {} for qid in now["money"]}
    db = sqlite3.connect(":memory:")
    db.executescript(build_db.SCHEMA)
    build_db.fill(db, lambda commit: now)
    one = lambda sql: db.execute(sql).fetchone()[0]
    assert one("SELECT count(*) FROM questions") == sum(map(len, TOPICS.values()))
    assert one("SELECT count(*) FROM questions WHERE facts_checked IS NULL") == len(TOPICS["money"])
    assert one("SELECT count(*) FROM search WHERE search MATCH 'ИДЕМПОТЕНТНОСТЬ'")


def test_simple_explanations_name_real_cards():
    """Слово без карточки раньше молча пропадало со страницы «Просто о сложном»."""
    data = lambda name: json.loads((ROOT / "src/data" / f"{name}.json").read_text(encoding="utf-8"))
    terms = {t[0] for g in data("dict-terms") for t in g["terms"]}
    assert not {k for e in data("eli5-topics") for k in e["k"]} - terms


def test_drill_questions_lead_to_existing_topic_answers():
    data = lambda name: json.loads((ROOT / "src/data" / f"{name}.json").read_text(encoding="utf-8"))
    known = {f'{lesson["topicId"]}/{question["id"]}' for lesson in data("topic-lessons")["lessons"]
             for group in lesson["groups"] for question in group["questions"]}
    links = {link for name in ("drill-questions", "drill-shop-chain") for q in data(name) for link in q.get("t", [])}
    assert links and not links - known


def test_simple_explanations_lead_to_existing_topic_answers():
    """Неверная ссылка «Следующий вопрос» роняет скрипт всей страницы."""
    data = lambda name: json.loads((ROOT / "src/data" / f"{name}.json").read_text(encoding="utf-8"))
    known = {f'{lesson["topicId"]}/{question["id"]}' for lesson in data("topic-lessons")["lessons"]
             for group in lesson["groups"] for question in group["questions"]}
    for e in data("eli5-topics"):
        assert e["m"] and e["q"] and not set(e["q"]) - known, e["id"]
