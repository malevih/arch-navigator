"""The pilot is a scenario-specific learning path, not a replacement graph."""
import json
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
P = json.loads((ROOT / "src/data/bank-pilot.json").read_text())
G = json.loads((ROOT / "src/data/knowledge-graph.json").read_text())
C = json.loads((ROOT / "src/data/business-catalog.json").read_text())


def test_bank_route_grounded_in_canonical_topics_and_project():
    assert P["project"] == "bank"
    assert P["project"] in {p["id"] for p in C["projects"]}
    topics = {t["id"] for t in G["topics"]}
    direct = {l["topic"] for l in G["projectLinks"] if l["project"] == P["project"]}
    covered = {t["id"] for l in P["lessons"] for t in l["topics"]}
    assert direct <= covered <= topics
    assert len(P["lessons"]) == 10
    for l in P["lessons"]:
        assert len(l["topics"]) == len({t["id"] for t in l["topics"]})
        assert all(t["reason"].strip() for t in l["topics"])


def test_learning_sequence_and_question_contract():
    seen = set()
    for l in P["lessons"]:
        assert l["id"] not in seen
        assert all(r["id"] in seen and r["why"].strip() for r in l["requires"])
        assert len({r["id"] for r in l["requires"]}) == len(l["requires"])
        levels = [q.get("level", i) for i, q in enumerate(l["questions"])]
        assert levels[:3] == [0, 1, 2], "first three IDs are stable"
        assert set(levels) == {0, 1, 2}
        assert all(f[k].strip() for f in l.get("failures", []) for k in ("symptom", "cause", "guard"))
        assert all(q["prompt"].strip() and q["answer"].strip() and q["prompt"] != q["answer"] for q in l["questions"])
        assert all(l[k].strip() for k in ("what", "why", "example", "boundary", "outcome"))
        assert 2 <= len(l["mechanism"]) <= 4
        seen.add(l["id"])
    reachable = {P["lessons"][-1]["id"]}
    for l in reversed(P["lessons"]):
        if l["id"] in reachable:
            reachable.update(r["id"] for r in l["requires"])
    assert seen == reachable, "all route steps support the final challenge"


def test_sources_are_scoped_and_https():
    sources = {s["id"]: s for s in P["sources"]}
    assert len(sources) == len(P["sources"])
    assert all(urlparse(s["url"]).scheme == "https" and urlparse(s["url"]).hostname for s in sources.values())
    for l in P["lessons"]:
        assert l["sources"] and set(l["sources"]) <= set(sources)
