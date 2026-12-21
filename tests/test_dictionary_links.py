"""Stable dictionary identities, comparison links and canonical graph addresses."""
import json
from pathlib import Path
import re
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
def load(name):
    return json.loads((ROOT / "src/data" / f"{name}.json").read_text())


def test_dictionary_ids_and_comparison_edges():
    groups = load("dict-terms")
    terms = [t for g in groups for t in g["terms"]]
    ids = {t[6] for t in terms}
    assert len(ids) == len(terms) >= 232
    assert all(re.fullmatch(r"d-[a-z0-9-]+", t[6]) for t in terms)
    rels = load("dict-relations")
    assert len(rels) >= 167
    seen = set()
    for a, b, kind, description, common, difference in rels:
        assert a in ids and b in ids and a != b
        pair = frozenset([a, b])
        assert pair not in seen
        seen.add(pair)
        assert description and common and difference


def test_explicit_dictionary_topics_and_questions_are_valid():
    ids = {t[6] for g in load("dict-terms") for t in g["terms"]}
    topics = {t["id"] for t in load("knowledge-graph")["topics"]}
    questions = {(l["topicId"], q["id"]) for l in load("topic-lessons")["lessons"] for g in l["groups"] for q in g["questions"]}
    links = load("dict-topic-links")["links"]
    assert len({l["termId"] for l in links}) >= 24
    assert len({(l["termId"], l["topicId"], l.get("questionId")) for l in links}) == len(links)
    for link in links:
        assert link["termId"] in ids and link["topicId"] in topics
        if "questionId" in link:
            assert (link["topicId"], link["questionId"]) in questions
    assert any(l["termId"] == "d-db-4" and l.get("questionId") == "acid" for l in links)
