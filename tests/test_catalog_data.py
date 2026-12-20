"""Contract for catalogue candidates; thematic coverage is not mastery."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "src/data/business-catalog.json").read_text())

def test_catalog_integrity():
    groups, domains, projects = (DATA[k] for k in ["groups", "domains", "projects"])
    def ids(records):
        result = {r["id"] for r in records}
        assert len(result) == len(records)
        assert all(re.fullmatch(r"[a-z][a-z0-9-]*", x) for x in result)
        return result
    gids, dids, pids = map(ids, (groups, domains, projects))
    assert len(gids) == 6 and len(pids) == 32 and len(dids) == 16
    for p in projects:
        assert p["group"] in gids
        assert len(p["domains"]) == len(set(p["domains"])) >= 3
        assert set(p["domains"]) <= dids
        assert 0 < len(p["problem"]) <= 180
        assert 0 < len(p["question"]) <= 220
    assert {p["group"] for p in projects} == gids
    assert {d for p in projects for d in p["domains"]} == dids
