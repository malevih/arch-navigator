"""Standalone SQLite teaching example. Run: python examples/bank_transaction.py.

Uses a temporary file, two connections, one currency and no external effects.
Tests transaction rollback, not crash durability or concurrent balance updates.
"""
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

SCHEMA = """
CREATE TABLE accounts (
    id TEXT PRIMARY KEY NOT NULL,
    currency TEXT NOT NULL CHECK(currency = 'EUR'),
    opening_minor INTEGER NOT NULL CHECK(opening_minor >= 0)
);
CREATE TABLE transfers (
    id TEXT PRIMARY KEY NOT NULL,
    sender TEXT NOT NULL REFERENCES accounts(id),
    recipient TEXT NOT NULL REFERENCES accounts(id),
    amount_minor INTEGER NOT NULL CHECK(amount_minor > 0),
    status TEXT NOT NULL CHECK(status IN ('pending', 'posted')),
    CHECK(sender <> recipient)
);
CREATE TABLE postings (
    transfer_id TEXT NOT NULL REFERENCES transfers(id),
    account_id TEXT NOT NULL REFERENCES accounts(id),
    delta_minor INTEGER NOT NULL CHECK(delta_minor <> 0),
    PRIMARY KEY (transfer_id, account_id)
);
INSERT INTO accounts VALUES ('A', 'EUR', 10000), ('B', 'EUR', 2000);
"""


def connect(path):
    connection = sqlite3.connect(path, isolation_level=None)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def snapshot(connection):
    balances = dict(connection.execute("""
        SELECT a.id, a.opening_minor + COALESCE(SUM(p.delta_minor), 0)
        FROM accounts a LEFT JOIN postings p ON a.id = p.account_id
        GROUP BY a.id, a.opening_minor ORDER BY a.id
    """))
    transfers = list(connection.execute("SELECT id, status FROM transfers ORDER BY id"))
    postings = list(connection.execute("""
        SELECT transfer_id, account_id, delta_minor FROM postings
        ORDER BY transfer_id, account_id
    """))
    return {"balances": balances, "transfers": transfers, "postings": postings}


class InjectedFailure(Exception):
    pass


def record_transfer(connection, *, fail_after_debit=False, before_commit=None):
    # Single-writer demonstration only; concurrency is a separate lesson.
    connection.execute("BEGIN")
    try:
        before = snapshot(connection)
        if before["balances"]["A"] < 3000:
            raise ValueError("Insufficient funds")
        connection.execute("INSERT INTO transfers VALUES (?, ?, ?, ?, ?)",
                           ("T1", "A", "B", 3000, "pending"))
        connection.execute("INSERT INTO postings VALUES (?, ?, ?)", ("T1", "A", -3000))
        if before_commit:
            before_commit()
        if fail_after_debit:
            raise InjectedFailure("Controlled failure after first posting")
        connection.execute("INSERT INTO postings VALUES (?, ?, ?)", ("T1", "B", 3000))
        total, count = connection.execute("""
            SELECT SUM(delta_minor), COUNT(*) FROM postings WHERE transfer_id = ?
        """, ("T1",)).fetchone()
        if total != 0 or count != 2:
            raise ValueError("Ledger invariant violated")
        connection.execute("UPDATE transfers SET status = ? WHERE id = ?", ("posted", "T1"))
        connection.execute("COMMIT")
    except Exception:
        if connection.in_transaction:
            connection.execute("ROLLBACK")
        raise


def run_demo():
    with TemporaryDirectory() as directory:
        path = Path(directory) / "ledger.db"
        with closing(connect(path)) as writer, closing(connect(path)) as reader:
            writer.executescript(SCHEMA)
            initial = snapshot(reader)
            during = []
            try:
                record_transfer(writer, fail_after_debit=True,
                                before_commit=lambda: during.append(snapshot(reader)))
            except InjectedFailure:
                pass
            else:
                raise AssertionError("Failure was not injected")
            after_rollback = snapshot(reader)
            record_transfer(writer, before_commit=lambda: during.append(snapshot(reader)))
            after_commit = snapshot(reader)
            return {"initial": initial, "during": during,
                    "after_rollback": after_rollback, "after_commit": after_commit}


if __name__ == "__main__":
    import pprint
    pprint.pp(run_demo())
