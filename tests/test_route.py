"""Маршрут: ссылки шагов живые, порядок шагов не спорит с картой связей тем."""
import json
from pathlib import Path

DATA = Path(__file__).parents[1] / "src" / "data"


def load(name):
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))


STEPS = load("route")
ORDER = {s["id"]: i for i, s in enumerate(STEPS)}
TRACK = {s["id"]: s["t"] for s in STEPS}


def test_links_exist():
    topics = {t["id"] for t in load("knowledge-graph")["topics"]}
    questions = {f'{l["topicId"]}/{q["id"]}' for l in load("topic-lessons")["lessons"]
                 for g in l["groups"] for q in g["questions"]}
    words = {t[6] for x in load("dict-terms") for t in x["terms"]}
    practice = {"bank/" + l["id"] for l in load("bank-pilot")["lessons"]}
    practice |= {"audio/" + l["id"] for l in load("learning-path")["lessons"]}
    used = [t for s in STEPS for t in s.get("topics", [])]
    assert len(ORDER) == len(STEPS) and len(used) == len(set(used)) and set(used) <= topics
    for s in STEPS:
        assert set(s.get("q", [])) <= questions, s["id"]
        assert set(s.get("w", [])) <= words, s["id"]
        assert set(s.get("need", [])) <= set(ORDER), s["id"]
    done = [p for s in STEPS for p in s.get("pr", [])]
    assert sorted(done) == sorted(practice), "каждый урок «Пути понимания» стоит в одном шаге"


def test_order_and_independent_branches():
    step = {t: s["id"] for s in STEPS for t in s.get("topics", [])}
    for e in load("knowledge-graph")["edges"]:
        a, b = step.get(e["source"]), step.get(e["target"])
        if e["type"] == "prerequisite" and a and b and a != b:
            assert ORDER[a] < ORDER[b], (a, b)
            assert TRACK[a] in ("base", TRACK[b]), "ветки не зависят друг от друга"
