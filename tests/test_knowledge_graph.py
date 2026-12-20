"""The canonical graph must be valid before content is published."""
from collections import Counter, defaultdict
from graphlib import TopologicalSorter
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
K = json.loads((ROOT / "src/data/knowledge-graph.json").read_text())
B = json.loads((ROOT / "src/data/business-catalog.json").read_text())
TOPICS = {t["id"]: t for t in K["topics"]}
PROJECTS = {p["id"] for p in B["projects"]}
DOMAINS = {d["id"] for d in B["domains"]}

def test_topic_contract():
    assert len(TOPICS) == len(K["topics"]) >= 80
    assert {t["domain"] for t in TOPICS.values()} == DOMAINS
    for id, t in TOPICS.items():
        assert re.fullmatch(r"[a-z][a-z0-9-]*", id)
        assert t["level"] in {"foundation", "mechanism", "engineering"}
        assert 0 < len(t["summary"]) <= 250
        assert t["references"] and len(t["references"]) == len(set(t["references"]))
        assert all(re.fullmatch(r"(g|e|lp)-[a-z][a-z0-9-]*", r) for r in t["references"])

def test_typed_edges_have_valid_endpoints_and_prerequisites_are_acyclic():
    prereqs = {id: set() for id in TOPICS}
    pairs = set()
    for e in K["edges"]:
        a, b, kind = e["source"], e["target"], e["type"]
        assert a in TOPICS and b in TOPICS and a != b
        pair = frozenset([a,b])
        assert pair not in pairs, "avoid conflicting/redundant relations for one pair"
        pairs.add(pair)
        assert 0 < len(e["reason"]) <= 250
        if kind == "prerequisite":
            prereqs[b].add(a)
        else:
            assert kind in {"tradeoff", "complements"} and a < b
    order = list(TopologicalSorter(prereqs).static_order())
    assert set(order) == set(TOPICS)
    assert all(order.index(a) < order.index(b) for b, ins in prereqs.items() for a in ins)

def test_every_project_link_has_a_reason_and_all_topics_are_used():
    seen = set()
    direct = set()
    counts = Counter()
    for l in K["projectLinks"]:
        p,t = l["project"],l["topic"]
        assert p in PROJECTS and t in TOPICS and (p,t) not in seen
        assert 0 < len(l["reason"]) <= 180
        seen.add((p,t))
        direct.add(t)
        counts[p] += 1
    assert set(counts) == PROJECTS and min(counts.values()) >= 5
    # Every topic is either directly useful or a transitive learning prerequisite.
    closure = set(direct)
    while True:
        expanded = closure | {e["source"] for e in K["edges"] if e["type"]=="prerequisite" and e["target"] in closure}
        if expanded == closure:
            break
        closure = expanded
    assert closure == set(TOPICS)
    assert {TOPICS[t]["domain"] for t in direct} == DOMAINS
