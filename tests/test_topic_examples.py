"""Code examples in lessons print exactly what their trailing `  # …` comments promise."""
import contextlib
import io
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TOPICS = {"control-flow", "types-state", "functions", "data-structures", "complexity", "hash-tables",
          "crypto-hashes", "encryption", "key-management", "threat-model", "file-integrity",
          "authn", "tokens", "oidc", "tenant-isolation", "browser-security"}
NOT_PYTHON = ("ALTER TABLE", "CREATE TABLE", "<", "fetch(", "// ", "Content-Security-Policy")
EXAMPLES = [
    pytest.param(q["example"], id=f"{lesson['topicId']}/{q['id']}")
    for lesson in json.loads((ROOT / "src/data/topic-lessons.json").read_text())["lessons"]
    if lesson["topicId"] in TOPICS
    for q in [q for g in lesson["groups"] for q in g["questions"]] + lesson["checks"]
    if q.get("example") and not q["example"].startswith(NOT_PYTHON)
]


@pytest.mark.parametrize("code", EXAMPLES)
def test_example_output_matches_comments(code):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(code, {"__name__": "example"})
    promised = " ".join(re.findall(r"  # (.*)$", code, re.M))
    assert out.getvalue().split() == promised.split()
