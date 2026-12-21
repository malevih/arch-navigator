"""The canonical graph must be valid before content is published."""
from collections import Counter
from graphlib import TopologicalSorter
import json
import re
from urllib.parse import urlsplit
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
K = json.loads((ROOT / "src/data/knowledge-graph.json").read_text())
B = json.loads((ROOT / "src/data/business-catalog.json").read_text())
TOPICS = {t["id"]: t for t in K["topics"]}
PROJECTS = {p["id"] for p in B["projects"]}
DOMAINS = {d["id"] for d in B["domains"]}
SOURCES = {s["id"]: s for s in K["sources"]}
LEVEL_RANK = {"foundation": 0, "mechanism": 1, "engineering": 2}

def test_topic_contract():
    assert K["version"] == 2
    assert len(TOPICS) == len(K["topics"]) >= 118
    assert len({t["title"] for t in TOPICS.values()}) == len(TOPICS)
    assert {t["domain"] for t in TOPICS.values()} == DOMAINS
    for id, t in TOPICS.items():
        assert re.fullmatch(r"[a-z][a-z0-9-]*", id)
        assert t["level"] in {"foundation", "mechanism", "engineering"}
        assert 0 < len(t["summary"]) <= 250
        assert 0 < len(t["outcome"]) <= 220 and t["outcome"] != t["summary"]
        assert len(t["references"]) == len(set(t["references"]))
        assert t["sourceIds"] and len(t["sourceIds"]) == len(set(t["sourceIds"]))
        assert set(t["sourceIds"]) <= set(SOURCES)
        assert any(SOURCES[s]["kind"] == "reading" for s in t["sourceIds"])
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
            assert LEVEL_RANK[TOPICS[a]["level"]] <= LEVEL_RANK[TOPICS[b]["level"]], (a, b)
        else:
            assert kind in {"tradeoff", "complements"} and a < b
    assert all(prereqs[t] or TOPICS[t]["level"] == "foundation" for t in TOPICS), "advanced topics must be grounded"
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

def test_reading_sources_are_unique_and_safe():
    assert len(SOURCES) == len(K["sources"])
    assert len({s["url"] for s in SOURCES.values()}) == len(SOURCES)
    for id, s in SOURCES.items():
        assert re.fullmatch(r"[a-z][a-z0-9-]*", id)
        url = urlsplit(s["url"])
        assert url.scheme == "https" and url.hostname and not url.username
        assert s["kind"] in {"reading", "framework"}
        assert s["title"]
    assert set(SOURCES) == {i for t in TOPICS.values() for i in t["sourceIds"]}

def project_scope(project):
    result = {l["topic"] for l in K["projectLinks"] if l["project"] == project}
    while True:
        expanded = result | {e["source"] for e in K["edges"] if e["type"] == "prerequisite" and e["target"] in result}
        if expanded == result:
            return result
        result = expanded

def test_project_context_is_not_inflated_by_optional_implementations():
    bank = project_scope("bank")
    assert {"money", "numeric-representation", "transactions", "types-state"} <= bank
    assert "sql" not in bank
    search = project_scope("search")
    assert {"inverted-index", "complexity", "hash-tables", "experiments"} <= search
    assert not {"sql", "ml-inference", "ml-training"} & search
    game = project_scope("game")
    assert {"realtime-loop", "client-state", "time-order", "sockets"} <= game
    assert "browser-render" not in game
    vod = project_scope("vod")
    assert {"media-sampling", "estimation", "adaptive-streaming"} <= vod
    assert "webrtc" not in vod
    assert "sql" not in project_scope("payments")

def test_foundation_route_is_complete_and_respects_dependencies():
    order = K["foundationOrder"]
    assert len(order) == len(set(order))
    assert set(order) == {i for i, t in TOPICS.items() if t["level"] == "foundation"}
    for e in K["edges"]:
        if e["type"] == "prerequisite" and e["target"] in order:
            assert e["source"] in order and order.index(e["source"]) < order.index(e["target"])
