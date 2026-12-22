"""Validate the frozen evaluation and ensure summary arithmetic doesn't count guesses as grounded."""
import importlib.util
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("glossary_transfer_report", ROOT / "tools/glossary_transfer_report.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def load(path):
    return json.loads((ROOT / path).read_text())


def test_glossary_transfer_snapshot():
    report = load("docs/quality/glossary-transfer.json")
    original = load("docs/quality/glossary-blind-audit.json")
    cases = report["cases"]
    frozen = (json.dumps(cases, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    assert hashlib.sha256(frozen).hexdigest() == report["questionSnapshotSHA256"]
    assert len(cases) == 76 == len({c["caseId"] for c in cases})
    assert {c["id"] for c in cases} == set(original["updatedCardIds"])
    assert len({c["id"] for c in cases}) == 76
    assert all(len(c["criteria"]) == 2 and len(set(c["criteria"])) == 2 and c["question"] and c["expected"] for c in cases)
    original_cards = {x["id"]: x["reference"] for x in original["cards"]}
    for c in cases:
        assert c["materials"]["before"] == {key: original_cards[c["id"]][key] for key in ("term", "definition", "purpose", "example", "eli5")}
    assert {e["model"] for e in report["experiments"]} == {"gpt-6-luna", "gpt-5.6-luna"}
    experiments = {e["model"]: e for e in report["experiments"]}
    assert {t["caseId"] for t in experiments["gpt-6-luna"]["trials"]} == {c["caseId"] for c in cases}
    assert {t["caseId"] for t in experiments["gpt-5.6-luna"]["trials"]} == {c["caseId"] for c in cases[:24]}
    for e in report["experiments"]:
        for trial in e["trials"]:
            assert set(trial["arms"]) == set(mod.ARMS)
            for v in trial["arms"].values():
                assert v["response"]["answer"]
                assert isinstance(v["response"]["insufficient"], bool)
                assert len(v["response"]["evidence"]) <= 3
                assert isinstance(v["assessment"]["note"], str)
    assert mod.score_report(report) == report["summary"]
    assert {c["caseId"] for c in report["calibration"]} == {c["caseId"] for c in cases[:8]}
    assert mod.calibration_report(report) == report["calibrationSummary"]


def test_glossary_transfer_correctness_and_grounding_are_distinct():
    response = {"answer": "Correct but unsupported", "evidence": [], "insufficient": False}
    sample = {
        "cases": [{"caseId": "one", "criteria": ["x", "y"], "materials": {
            "before": {"definition": "x"}, "after": {"definition": "x and y"}}}],
        "experiments": [{"model": "test", "trials": [{"caseId": "one", "arms": {
            "control": {"response": response, "assessment": {"correct": [1, 1], "available": None, "grounded": None}},
            "before": {"response": response, "assessment": {"correct": [1, 1], "available": [1, 0], "grounded": [0, 0]}},
            "after": {"response": {**response, "evidence": ["x and y"]}, "assessment": {"correct": [1, 1], "available": [1, 1], "grounded": [1, 1]}},
        }}]}],
    }
    report = mod.score_report(sample)["test"]
    assert report["arms"]["before"]["fullyCorrect"] == 1
    assert report["arms"]["before"]["fullyGrounded"] == 0
    assert report["arms"]["before"]["available"] == 1
    assert report["arms"]["before"]["unavailableCriteria"] == 1
    assert report["arms"]["before"]["unsupportedDespiteCorrect"] == 1
    assert report["arms"]["after"]["fullyGrounded"] == 1
    assert report["groundedCaseTransitions"] == {"fail→pass": 1}
