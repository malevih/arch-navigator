import runpy
from pathlib import Path
from contextlib import closing
from tempfile import TemporaryDirectory
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
demo = runpy.run_path(str(ROOT / "examples/bank_transaction.py"))


def test_real_sqlite_transaction_rollback_and_visibility():
    s = demo["run_demo"]()
    assert s["during"] == [s["initial"], s["initial"]]
    assert s["after_rollback"] == s["initial"]
    assert s["after_commit"] == {
        "balances": {"A": 7000, "B": 5000},
        "transfers": [("T1", "posted")],
        "postings": [("T1", "A", -3000), ("T1", "B", 3000)],
    }
    assert sum(p[2] for p in s["after_commit"]["postings"]) == 0


def test_real_sqlite_rejects_invalid_schema_data():
    with TemporaryDirectory() as tmp, closing(demo["connect"](Path(tmp) / "ledger.db")) as db:
        db.executescript(demo["SCHEMA"])
        initial = demo["snapshot"](db)
        bad = [
            ("INSERT INTO transfers VALUES (?, ?, ?, ?, ?)", ("T2", "A", "B", None, "pending")),
            ("INSERT INTO transfers VALUES (?, ?, ?, ?, ?)", ("T2", "A", "Z", 3, "pending")),
            ("INSERT INTO transfers VALUES (?, ?, ?, ?, ?)", ("T2", "A", "B", -1, "pending")),
            ("INSERT INTO postings VALUES (?, ?, ?)", ("missing", "A", -10)),
        ]
        for sql, params in bad:
            try:
                db.execute(sql, params)
            except sqlite3.IntegrityError:
                pass
            else:
                raise AssertionError("Expected an integrity failure")
        assert demo["snapshot"](db) == initial
