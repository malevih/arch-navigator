"""Structural and executable checks for authored lessons, not proof of pedagogy."""
import json
import re
import subprocess
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
LESSONS = json.loads((ROOT / "src/data/topic-lessons.json").read_text())["lessons"]
TOPICS = {t["id"] for t in json.loads((ROOT / "src/data/knowledge-graph.json").read_text())["topics"]}


def test_topic_lessons_and_question_links():
    ids = {l["topicId"] for l in LESSONS}
    assert len(ids) == len(LESSONS) and ids <= TOPICS
    questions = {}
    for l in LESSONS:
        assert len(l["groups"]) == 3
        assert all(g["title"] and g["questions"] for g in l["groups"])
        qs = [q for g in l["groups"] for q in g["questions"]] + l["checks"]
        assert len(l["checks"]) >= 3
        assert len({q["id"] for q in qs}) == len(qs)
        for q in qs:
            assert re.fullmatch(r"[a-z0-9-]+", q["id"])
            assert q["question"].endswith(("?", ".")) and q["answer"].strip()
            questions[l["topicId"], q["id"]] = q
        assert len({r["id"] for r in l["readings"]}) == len(l["readings"])
        for r in l["readings"]:
            u = urlparse(r["url"])
            assert u.scheme == "https" and u.netloc and u.fragment
            assert r["guide"].strip()
    assert len({q["question"] for q in questions.values()}) == len(questions)
    for key, q in questions.items():
        for r in q.get("related", []):
            assert r["topic"] in TOPICS
            if "question" in r:
                assert (r["topic"], r["question"]) in questions
                assert (r["topic"], r["question"]) != key


def test_money_contract_exact_integer_conversion_and_errors():
    js = (ROOT / "src/js/08bb-topic-lessons.js").read_text()
    # Run the production parser (not a separately reimplemented test parser).
    contract = js[js.index("function moneyContract("):js.index("function moneyLabHTML(")]
    cases = [
        ("30.00", "EUR", {"ok": True, "amount_minor": 3000, "currency": "EUR"}),
        ("0.01", "EUR", {"ok": True, "amount_minor": 1, "currency": "EUR"}),
        ("17", "JPY", {"ok": True, "amount_minor": 17, "currency": "JPY"}),
        ("1.234", "KWD", {"ok": True, "amount_minor": 1234, "currency": "KWD"}),
        ("10000000.00", "EUR", {"ok": True, "amount_minor": 1000000000, "currency": "EUR"}),
        ("10.005", "EUR", "invalid_scale"), ("12.50", "JPY", "invalid_scale"),
        ("0", "EUR", "non_positive"), ("-1", "EUR", "non_positive"),
        ("10000000.01", "EUR", "out_of_range"), ("1", "USD", "unsupported_currency"),
        ("1", "__proto__", "unsupported_currency"), ("1e2", "EUR", "invalid_format"),
        ("30,00", "EUR", "invalid_format"), ("30\n", "EUR", "invalid_format"),
        ("", "EUR", "invalid_format"), (30, "EUR", "invalid_format"),
        ("9" * 65, "EUR", "invalid_format"),
    ]
    expected = [e if isinstance(e, dict) else {"ok": False, "error": e} for _, _, e in cases]
    command = contract + "\nconsole.log(JSON.stringify(" + json.dumps([[a, c] for a, c, _ in cases]) + ".map(([a,c])=>moneyContract(a,c))))"
    result = json.loads(subprocess.check_output(["node", "-e", command], text=True))
    assert result == expected


def test_lesson_worked_examples():
    assert len("AЯ€🙂".encode("utf-8")) == 10
    assert len("Aλ€🙂".encode("utf-8")) == 10
    assert len(("Я" * 100).encode("utf-8")) == len(("λ" * 100).encode("utf-8")) == 200
    assert "€".encode("utf-8").hex() == "e282ac"
    assert int.from_bytes(bytes.fromhex("0102"), "big") == 258
    assert int.from_bytes(bytes.fromhex("0102"), "little") == 513
    assert 0.1 + 0.2 != 0.3
    assert Decimal("0.1") + Decimal("0.2") == Decimal("0.3")
    fee = Decimal("10.60") * Decimal("0.025")
    assert fee == Decimal("0.265")
    assert fee.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) == Decimal("0.27")
    assert fee.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN) == Decimal("0.26")
