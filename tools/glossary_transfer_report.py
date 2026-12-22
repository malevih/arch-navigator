"""Recalculate glossary-transfer scores from the frozen response and assessment dataset.

No model calls: this verifies the experiment's arithmetic, IDs and evidence pointers.
Run from the repo: python tools/glossary_transfer_report.py
"""
import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARMS = ("control", "before", "after")


def score_report(report):
    """Count rubric items, full cases and paired transitions, never model opinions as mastery."""
    cases = {x["caseId"]: x for x in report["cases"]}
    if len(cases) != len(report["cases"]):
        raise ValueError("duplicate case IDs")
    result = {}
    for experiment in report["experiments"]:
        name = experiment["model"]
        if name in result:
            raise ValueError("duplicate experiment")
        trials = experiment["trials"]
        if len({x["caseId"] for x in trials}) != len(trials):
            raise ValueError("duplicate trial case IDs")
        scores = {}
        for arm in ARMS:
            correct = full = grounded = available = full_grounded = full_available = unsupported = 0
            incomplete = 0
            unavailable = incorrect_despite_material = unsupported_despite_correct = 0
            for t in trials:
                case = cases[t["caseId"]]
                v = t["arms"][arm]
                grades = v["assessment"]
                c = grades["correct"]
                if len(c) != len(case["criteria"]) or any(type(x) is not int or x not in (0, 1) for x in c):
                    raise ValueError("invalid correctness score")
                correct += sum(c)
                full += all(c)
                incomplete += v["response"]["insufficient"]
                if arm == "control":
                    if grades["available"] is not None or grades["grounded"] is not None or v["response"]["evidence"]:
                        raise ValueError("control arm must not have card support")
                    continue
                a, g = grades["available"], grades["grounded"]
                if any(len(q) != len(c) or any(type(x) is not int or x not in (0, 1) for x in q) for q in (a, g)):
                    raise ValueError("invalid support score")
                if any(ground > min(cor, avail) for cor, avail, ground in zip(c, a, g)):
                    raise ValueError("grounded must be both correct and supported")
                material = case["materials"][arm]
                quotes = v["response"]["evidence"]
                exact = any(q and any(q in field for field in material.values() if isinstance(field, str)) for q in quotes)
                if any(g) and not exact:
                    raise ValueError("grounded answer without exact evidence")
                available += sum(a)
                grounded += sum(g)
                full_available += all(a)
                full_grounded += all(g)
                unsupported += sum(c) - sum(g)
                unavailable += sum(1 - av for av in a)
                incorrect_despite_material += sum(av and not co for av, co in zip(a, c))
                unsupported_despite_correct += sum(av and co and not gr for av, co, gr in zip(a, c, g))
            scores[arm] = {
                "cases": len(trials), "criteria": sum(len(cases[t["caseId"]]["criteria"]) for t in trials),
                "correct": correct, "fullyCorrect": full, "insufficientResponses": incomplete,
                "grounded": grounded if arm != "control" else None,
                "fullyGrounded": full_grounded if arm != "control" else None,
                "available": available if arm != "control" else None,
                "fullyAvailable": full_available if arm != "control" else None,
                "correctWithoutGrounding": unsupported if arm != "control" else None,
                "unavailableCriteria": unavailable if arm != "control" else None,
                "incorrectDespiteMaterial": incorrect_despite_material if arm != "control" else None,
                "unsupportedDespiteCorrect": unsupported_despite_correct if arm != "control" else None,
            }
        transitions = Counter()
        for t in trials:
            before = all(t["arms"]["before"]["assessment"]["grounded"])
            after = all(t["arms"]["after"]["assessment"]["grounded"])
            transitions[("pass" if before else "fail") + "→" + ("pass" if after else "fail")] += 1
        result[name] = {"arms": scores, "groundedCaseTransitions": dict(sorted(transitions.items()))}
    return result


def calibration_report(report):
    """Agreement on individual binary rubric values; not an independent mastery measure."""
    primary = {
        (trial["caseId"], arm): value["assessment"]
        for experiment in report["experiments"] if experiment["model"] == "gpt-5.6-luna"
        for trial in experiment["trials"]
        for arm, value in trial["arms"].items()
    }
    result = {k: {"agree": 0, "total": 0} for k in ("correct", "available", "grounded")}
    seen = set()
    for case in report["calibration"]:
        for arm, value in case["arms"].items():
            key = case["caseId"], arm
            if key in seen:
                raise ValueError("duplicate calibration assessment")
            seen.add(key)
            baseline = primary[key]
            for metric, count in result.items():
                a, b = baseline[metric], value[metric]
                if a is None:
                    if b is not None:
                        raise ValueError("calibration control must not have support scores")
                    continue
                if a is None or b is None or len(a) != len(b):
                    raise ValueError("invalid calibration score")
                if any(type(x) is not int or x not in (0, 1) for x in b):
                    raise ValueError("invalid calibration binary value")
                count["total"] += len(a)
                count["agree"] += sum(x == y for x, y in zip(a, b))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", type=Path, default=ROOT / "docs/quality/glossary-transfer.json")
    args = parser.parse_args()
    report = json.loads(args.path.read_text())
    print(json.dumps({"experiments": score_report(report), "calibration": calibration_report(report)}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
