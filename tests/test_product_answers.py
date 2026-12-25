"""Сквозные ответы продуктов: ссылки ведут на готовые ответы, пример делает то, что обещает."""
import contextlib
import io
import json
import re
from pathlib import Path

import pytest

DATA = Path(__file__).resolve().parents[1] / "src/data"
load = lambda name: json.loads((DATA / name).read_text())
ANSWERS = load("product-answers.json")["answers"]


@pytest.mark.parametrize("answer", ANSWERS, ids=lambda a: a["projectId"])
def test_product_answer(answer):
    questions = {(l["topicId"], q["id"]) for l in load("topic-lessons.json")["lessons"] for g in l["groups"] for q in g["questions"]}
    needed = {l["topic"] for l in load("knowledge-graph.json")["projectLinks"] if l["project"] == answer["projectId"]}
    links = [(r["topic"], r["question"]) for part in ("steps", "failures", "asks") for x in answer[part] for r in x["related"]]
    assert set(links) <= questions
    assert needed and needed <= {t for t, _ in links}, "ответ опирается на каждую тему продукта"
    assert 3 <= sum(q.get("main", False) for q in answer["asks"]) <= 5
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(answer["example"], {"__name__": "example"})
    promised = " ".join(m for line in answer["example"].splitlines() if "print(" in line for m in re.findall(r"  # (.*)$", line))
    assert out.getvalue().split() == promised.split()
