"""Database lessons: runnable examples give exactly the rows and values shown under them."""
import contextlib
import io
import json
import os
import re
import sqlite3
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = {
    (lesson["topicId"], q["id"]): q["example"]
    for lesson in json.loads((ROOT / "src/data/topic-lessons.json").read_text())["lessons"]
    for q in [q for g in lesson["groups"] for q in g["questions"]] + lesson["checks"]
    if q.get("example")
}
DATA = """
CREATE TABLE clients (id int, name text);
CREATE TABLE deals (id int, client_id int);
CREATE TABLE items (id int, deal_id int, name text, amount_cents int);
INSERT INTO clients VALUES (1, 'Daisy'), (2, 'Vector'), (3, 'North');
INSERT INTO deals VALUES (101, 1), (102, 2);
INSERT INTO items VALUES (1, 101, 'license', 3000), (2, 101, 'training', 2000), (3, 101, 'support', 1000);
"""


# The other SQL examples need PostgreSQL; they were run by hand (docs/quality/TOPIC-database.md).
@pytest.mark.parametrize("name", ["join", "left", "sum-twice", "group", "where-left"])
def test_sql_rows(name):
    code = EXAMPLES["sql", name]
    db = sqlite3.connect(":memory:")
    db.executescript(DATA)
    rows = [["NULL" if v is None else str(v) for v in row] for row in db.execute(code)]
    assert rows == [line.split() for line in re.findall(r"^-- (.*)$", code, re.M)]


@pytest.mark.parametrize("key", [k for k in EXAMPLES if k[0] in ("partitioning", "distributed-consistency")
                                 and "print(" in EXAMPLES[k]], ids="/".join)
def test_python_output(key):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(EXAMPLES[key], {"__name__": "example"})
    assert out.getvalue().split() == " ".join(re.findall(r"  # (.*)$", EXAMPLES[key], re.M)).split()


def test_safe_replace_keeps_old_file_on_failure(tmp_path, monkeypatch):
    env = {}
    exec(EXAMPLES["filesystem", "rename"], env)
    target = tmp_path / "plan"
    env["save"](target, b"old")
    env["save"](target, b"new")
    assert target.read_bytes() == b"new"

    def fail(*_):
        raise OSError("disk full")
    monkeypatch.setattr(os, "fsync", fail)
    with pytest.raises(OSError):
        env["save"](target, b"broken")
    assert target.read_bytes() == b"new" and [p.name for p in tmp_path.iterdir()] == ["plan"]
