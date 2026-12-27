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


def test_lesson_text_cannot_close_page_script():
    closings = (ROOT / "src/template.html").read_text().count("</script")
    for page in ("index.html", "en/index.html", "uk/index.html"):
        assert (ROOT / page).read_text().count("</script") == closings, page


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

def test_ready_bank_steps_have_authored_prerequisites():
    pilot = json.loads((ROOT / "src/data/bank-pilot.json").read_text())["lessons"]
    ids = {l["topicId"] for l in LESSONS}
    for step in pilot[:4] + [l for l in pilot if l["id"] in ("idempotency", "events")]:
        assert {t["id"] for t in step["topics"]} <= ids


def test_runtime_lab_transitions_and_failure_boundaries():
    js = (ROOT / "src/js/08bc-runtime-lab.js").read_text()
    # Exercise the production transition function, independently of the DOM.
    reducer = js[:js.index("const runtimeLabStates")]
    sequences = [
        ["commit"],  # cannot commit without preparation
        ["prepare", "query-b", "restart-a", "query-b"],
        ["prepare", "commit", "restart-a", "query-b"],
        ["prepare", "query-b", "commit", "query-b"],
        ["prepare", "commit", "restart-a", "prepare", "commit", "query-b"],
        ["prepare", "commit", "reset"],
    ]
    script = reducer + "\nconsole.log(JSON.stringify(" + json.dumps(sequences) + ".map(actions=>actions.reduce((states,action)=>[...states,runtimeLabTransition(states.at(-1),action)],[runtimeLabInitial()]))))"
    result = json.loads(subprocess.check_output(["node", "-e", script], text=True))
    assert result[0][-1] == {"a": None, "b": None, "db": None, "event": "ready"}
    assert result[1][1]["a"] == "prepared" and result[1][1]["db"] is None
    assert result[1][-1] == {"a": None, "b": "not_found", "db": None, "event": "missing"}
    assert result[2][-1] == {"a": None, "b": "posted", "db": "posted", "event": "found"}
    assert result[3][2]["b"] == "not_found" and result[3][2]["db"] is None
    assert result[3][3]["b"] == "not_found" and result[3][3]["db"] == "posted"
    assert result[3][-1]["b"] == "posted"
    assert result[4][3] == result[4][4] == result[4][5]  # committed T1 cannot be prepared/committed again
    assert result[4][-1]["db"] == "posted" and result[4][-1]["b"] == "posted"
    assert result[5][-1] == result[5][0]


def test_ledger_lab_conservation_and_terminal_states():
    js = (ROOT / "src/js/08bd-ledger-lab.js").read_text()
    reducer = js[:js.index("const ledgerLabStates")]
    script = reducer + r"""
const assert=require("node:assert/strict");
const empty=ledgerLabInitial();
const step=(s,a,i)=>ledgerLabTransition(s,a,i);
for(const invalid of ["0","-1","1.5","01","1e3","1000000001","", "1\n",3000]) {
  const x=step(empty,"create",invalid);
  assert.equal(x.event,"invalid");assert.equal(x.t1,null);
}
assert.equal(step(empty,"post"),empty);
for (const amount of [1,3000,10000,10001,1000000000]) {
  const s=step(empty,"create",String(amount));
  assert.equal(s.t1.status,"pending");
  assert.deepEqual(s.postings,[]);
  assert.equal(ledgerLabBalance(s,"A"),10000);
  const p=step(s,"post");
  if(amount>10000){
    assert.equal(p.t1.status,"rejected");
    assert.deepEqual(p.postings,[]);
    assert.equal(step(p,"reverse"),p);
    continue;
  }
  assert.equal(p.t1.status,"posted");
  assert.equal(p.postings.length,2);
  assert.equal(ledgerLabBalance(p,"A"),10000-amount);
  assert.equal(ledgerLabBalance(p,"B"),2000+amount);
  assert.equal(step(p,"post"),p);
  assert.equal(step(p,"reject"),p);
  const r=step(p,"reverse");
  assert.equal(r.t2.reverses,"T1");
  assert.equal(r.t1.status,"posted");
  assert.equal(r.postings.length,4);
  assert.deepEqual(r.postings.slice(0,2),p.postings);
  assert.equal(step(r,"reverse"),r);
  assert.equal(ledgerLabBalance(r,"A"),10000);
  assert.equal(ledgerLabBalance(r,"B"),2000);
  for(const id of ["T1","T2"])
    assert.equal(r.postings.filter(x=>x.transfer===id).reduce((sum,x)=>sum+x.delta,0),0);
  assert.deepEqual(step(r,"reset"),empty);
}
const rejected=step(step(empty,"create","1"),"reject");
assert.equal(rejected.t1.status,"rejected");
assert.deepEqual(rejected.postings,[]);
assert.equal(step(rejected,"post"),rejected);
"""
    subprocess.check_call(["node", "-e", script])


def test_knowledge_map_has_complete_first_pass():
    """Every published topic has a reachable lesson. Depth is reviewed separately."""
    assert {l["topicId"] for l in LESSONS} == TOPICS
    for lesson in LESSONS:
        ids = {q["id"] for group in lesson["groups"] for q in group["questions"]}
        assert set(lesson.get("main", [])) <= ids, lesson["topicId"]


# Topic IDs in the #44 cohort, independent of lesson order and future additions.
STREAMS_MEDIA_ML = {
    "event-time", "stream-processing", "etl-cdc", "olap", "time-series", "mqtt",
    "media-sampling", "media-codec", "adaptive-streaming", "webrtc", "gpu",
    "ml-training", "ml-inference", "batching", "embeddings", "rag", "eval",
    "agents", "recommender", "experiments",
}


def test_new_topics_link_to_prior_questions():
    question_ids = {(l["topicId"], q["id"]) for l in LESSONS
                    for g in l["groups"] for q in g["questions"]}
    lessons = {l["topicId"]: l for l in LESSONS}
    for topic in STREAMS_MEDIA_ML:
        targets = {(r["topic"], r.get("question"))
                   for g in lessons[topic]["groups"] for q in g["questions"]
                   for r in q.get("related", []) if r["topic"] not in STREAMS_MEDIA_ML}
        assert targets & question_ids, topic


def test_glossary_purpose_is_not_a_copied_lesson_answer():
    data = ROOT / "src/data"
    terms = {t[6]: t for g in json.loads((data / "dict-terms.json").read_text())
             for t in g["terms"]}
    links = json.loads((data / "dict-topic-links.json").read_text())["links"]
    for lesson in LESSONS:
        topic = lesson["topicId"]
        if topic not in STREAMS_MEDIA_ML:
            continue
        answers = {q["answer"].strip() for g in lesson["groups"] for q in g["questions"]}
        linked = [terms[r["termId"]] for r in links
                  if r["topicId"] == topic and r.get("questionId")]
        assert linked, topic
        for term in linked:
            purpose = term[3].strip()
            assert purpose and purpose not in answers, (topic, term[6])
