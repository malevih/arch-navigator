"""Data-level checks: stable identifiers, DAG, coverage and editorial limits."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = json.loads((ROOT / "src/data/learning-path.json").read_text())
LESSONS = D["lessons"]
ID = re.compile(r"^[a-z][a-z0-9-]*$")

def test_path_is_ordered_connected_and_has_no_dangling_edges():
    seen = set()
    edges = set()
    assert D["version"] == 1
    assert len(LESSONS) == 11
    assert [l["id"] for l in LESSONS if not l["requires"]] == ["runtime"]
    stages = ["base", "special", "engineer"]
    assert [stages.index(l["stage"]) for l in LESSONS] == sorted(stages.index(l["stage"]) for l in LESSONS)
    for l in LESSONS:
        assert ID.fullmatch(l["id"]) and l["id"] not in seen
        for r in l["requires"]:
            assert r["id"] in seen, "prerequisites must precede the lesson (implies acyclic)"
            edge = (r["id"], l["id"])
            assert edge not in edges
            assert 5 <= len(r["why"]) <= 160
            edges.add(edge)
        seen.add(l["id"])
        assert l["refs"] and len(set(l["refs"])) == len(l["refs"])
        assert all(ID.fullmatch(id) for id in l["refs"])
    reaches_capstone = {"system"}
    for l in reversed(LESSONS):
        if l["id"] in reaches_capstone:
            reaches_capstone |= {r["id"] for r in l["requires"]}
    assert reaches_capstone == seen

def test_question_ids_keys_and_content_contract():
    seen = set()
    for l in LESSONS:
        assert len(l["model"]) <= 250
        assert len(l["boundary"]) <= 220
        assert len(l["questions"]) == 2
        assert 2 <= len(l["rubric"]) <= 4
        assert l["design"] and len(l["design"]) <= 300
        for q in l["questions"]:
            assert ID.fullmatch(q["id"]) and q["id"] not in seen
            assert q["id"].startswith(l["id"] + "-")
            seen.add(q["id"])
            ids = {o["id"] for o in q["options"]}
            assert len(q["options"]) == len(ids) == 3
            assert q["correct"] in ids
            assert len({o["text"] for o in q["options"]}) == len(ids)
            assert q["prompt"] and q["why"]
        assert l["questions"][0]["id"].endswith("-basic")
        assert l["questions"][1]["id"].endswith("-special")
