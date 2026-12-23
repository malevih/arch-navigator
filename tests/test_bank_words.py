"""Каждое слово урока открывает значение, у каждого урока есть ответы на вопросы читателя."""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    return json.loads((ROOT / "src" / name).read_text(encoding="utf-8"))


W = load("data/bank-words.json")
P = load("data/bank-pilot.json")
TEXT_KEYS = ("title", "what", "why", "outcome", "example", "boundary")


def lesson_texts(lesson):
    yield from (lesson[k] for k in TEXT_KEYS)
    yield from lesson["mechanism"]
    yield from (q[k] for q in lesson["questions"] for k in ("prompt", "answer"))
    for f in lesson.get("failures", []):
        yield from (f["symptom"], f["cause"], f["guard"])


def form(f):
    safe = lambda t: re.escape(t).replace(r"\*", r"[^\W\d_]*")
    if f == f.upper() or f[0] == f[0].upper():
        return safe(f)
    return f"[{f[0]}{f[0].upper()}]" + safe(f[1:])


def pattern(forms):
    return re.compile(rf"(?<!\w)(?:{'|'.join(map(form, forms.split('|')))})(?!\w)")


def test_words_and_asks_are_complete():
    ids = [w["id"] for w in W["words"]]
    assert len(ids) == len(set(ids))
    assert all(w["term"].strip() and w["meaning"].strip() for w in W["words"])
    assert set(W["asks"]) == {l["id"] for l in P["lessons"]}
    questions = [a["question"] for asks in W["asks"].values() for a in asks]
    assert len(questions) == len(set(questions))
    assert all(a["question"].endswith("?") and a["answer"].strip() for asks in W["asks"].values() for a in asks)


@pytest.mark.parametrize("lang", ["ru", "en", "uk"])
def test_every_word_is_reachable_from_a_lesson(lang):
    tr = {} if lang == "ru" else load(f"i18n/{lang}.json")
    texts = [tr.get(t, t) for l in P["lessons"] for t in lesson_texts(l)] + [tr.get(P["scenario"], P["scenario"])]
    unused = [w["id"] for w in W["words"] if not any(pattern(tr.get(w["forms"], w["forms"])).search(t) for t in texts)]
    assert unused == []


def test_related_links_exist():
    topics = {t["id"] for t in load("data/knowledge-graph.json")["topics"]}
    lessons = {l["topicId"]: {q["id"] for g in l["groups"] for q in g["questions"]} for l in load("data/topic-lessons.json")["lessons"]}
    terms = {t[6] for g in load("data/dict-terms.json") for t in g["terms"]}
    for item in W["words"] + [a for asks in W["asks"].values() for a in asks]:
        for r in item.get("related", []):
            assert r["topic"] in topics
            if "question" in r:
                assert r["question"] in lessons[r["topic"]]
        assert "dict" not in item or item["dict"] in terms


def test_main_questions_are_few_and_exist():
    assert all(3 <= sum(a.get("main", False) for a in asks) <= 5 for asks in W["asks"].values())
    for l in load("data/topic-lessons.json")["lessons"]:
        ids = {q["id"] for g in l["groups"] for q in g["questions"]}
        assert set(l.get("main", [])) <= ids and len(l.get("main", [])) <= 5
