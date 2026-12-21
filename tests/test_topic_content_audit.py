"""Structural checks for the review snapshot; these do not certify the pedagogy."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GRAPH = json.loads((ROOT / "src/data/knowledge-graph.json").read_text())
CATALOG = json.loads((ROOT / "src/data/business-catalog.json").read_text())


def read_table(name):
    with (ROOT / "docs" / name).open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    assert rows and all(None not in row and None not in row.values() for row in rows)
    return rows


def test_topic_review_covers_every_topic_once():
    rows = read_table("topic-content-audit.tsv")
    topics = {t["id"]: t for t in GRAPH["topics"]}
    assert len(rows) == len(topics) == len({r["topic"] for r in rows})
    assert {r["topic"] for r in rows} == set(topics)
    for r in rows:
        assert r["title"] == topics[r["topic"]]["title"]
        assert r["target_outcome"] == topics[r["topic"]]["outcome"]
        assert r["references"] == ", ".join(topics[r["topic"]]["references"]), r["topic"]
        assert r["depth"] in {"0", "1", "2", "3"}
        assert r["outcome"] in {"missing", "partial", "covered"}
        assert r["assessment"] in {"none", "partial", "aligned"}
        assert all(r[k].strip() for k in ("evidence", "gap", "next_question", "expected"))
        if not r["references"]:
            assert (r["depth"], r["outcome"], r["assessment"]) == ("0", "missing", "none")
        if r["outcome"] == "missing":
            assert r["depth"] == "0"
        if r["assessment"] == "aligned":
            assert r["outcome"] == "covered"


def test_project_review_covers_catalog_questions_and_uses_linked_topics():
    rows = read_table("project-question-audit.tsv")
    projects = {p["id"]: p for p in CATALOG["projects"]}
    assert len(rows) == len(projects) == len({r["project"] for r in rows})
    assert {r["project"] for r in rows} == set(projects)
    for r in rows:
        assert r["title"] == projects[r["project"]]["title"]
        assert r["question"] == projects[r["project"]]["question"]
        assert r["status"] in {"answerable", "partial", "missing"}
        assert r["evidence_and_gap"].strip() and r["acceptance"].strip()
        direct = {l["topic"] for l in GRAPH["projectLinks"] if l["project"] == r["project"]}
        core = r["core_topics"].split(",")
        assert len(core) >= 2 and len(core) == len(set(core))
        assert set(core) <= direct, r["project"]
