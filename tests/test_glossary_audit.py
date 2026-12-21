"""The audit is a snapshot; coverage must not silently drift from published routes."""
import json
import re
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]

def load(path):
    return json.loads((ROOT / path).read_text())

def test_glossary_coverage_inventory():
    report = load("docs/quality/glossary-coverage.json")
    graph = load("src/data/knowledge-graph.json")
    links = load("src/data/dict-topic-links.json")["links"]
    lessons = load("src/data/topic-lessons.json")["lessons"]
    questions = {(l["topicId"], q["id"]) for l in lessons for g in l["groups"] for q in g["questions"]}
    source = (ROOT / "src/js/08bb-topic-lessons.js").read_text()
    aliases = {(t, q) for t, q, _ in re.findall(r'\["([^"]+)","([^"]+)","([^"]+)"\]', source.split("direct links.")[-1].split(".map(([t,q,name])")[0]) if (t, q) in questions}
    ids = {t[6] for g in load("src/data/dict-terms.json") for t in g["terms"]}
    rows = report["topics"]
    assert len(rows) == len({r["topicId"] for r in rows}) == len(graph["topics"])
    assert {r["topicId"] for r in rows} == {t["id"] for t in graph["topics"]}
    assert {l["termId"] for l in links} == ids
    for r in rows:
        t = r["topicId"]
        assert set(r["termIds"]) == {l["termId"] for l in links if l["topicId"] == t}
        assert set(r["aliasQuestionIds"]) == {q for a, q in aliases if a == t}
        assert set(r["relatedCandidates"]) <= ids - set(r["termIds"])
        assert r["status"] == ("linked" if r["termIds"] else "alias-only" if r["aliasQuestionIds"] else "missing")

def test_blind_audit_snapshot_is_complete():
    report = load("docs/quality/glossary-blind-audit.json")
    cards = report["cards"]
    ids = {t[6] for g in load("src/data/dict-terms.json") for t in g["terms"]}
    assert len(cards) == 232 == len({c["id"] for c in cards})
    assert {c["id"] for c in cards} <= ids
    assert all(len(c["answers"]) == 2 and all(a["answer"] for a in c["answers"]) for c in cards)
    assert Counter(c["review"]["verdict"] for c in cards) == report["baselineVerdicts"]
    assert all(c["reference"]["id"] == c["review"]["id"] == c["id"] for c in cards)
    assert set(report["updatedCardIds"]) <= ids
    comparisons = report["comparisonReview"]
    assert comparisons["reviewed"] == 167
    assert all(set(x["pair"]) <= ids for x in comparisons["issues"])
