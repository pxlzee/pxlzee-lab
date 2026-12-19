"""Safely clean a *copy* of a small inventory SQLite database.

The pattern this practices: when a database needs a fresh start but its
master data (vendors and items) should survive, never edit the only copy.
Copy the file first, clear transactional tables on the copy in
foreign-key-safe order, reset stock to zero, then verify counts,
``integrity_check`` and ``foreign_key_check`` before trusting the result.

All demo data here is synthetic.
"""

from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path

MASTER_TABLES = ("vendors", "items")
# Children before parents so foreign keys stay satisfied while deleting.
TRANSACTION_TABLES = ("sale_items", "sales", "stock_ledger", "customers")

SCHEMA = """
CREATE TABLE vendors (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE items (
    id INTEGER PRIMARY KEY,
    vendor_id INTEGER NOT NULL REFERENCES vendors(id),
    name TEXT NOT NULL,
    stock INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE sales (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    total INTEGER NOT NULL
);
CREATE TABLE sale_items (
    id INTEGER PRIMARY KEY,
    sale_id INTEGER NOT NULL REFERENCES sales(id),
    item_id INTEGER NOT NULL REFERENCES items(id),
    qty INTEGER NOT NULL
);
CREATE TABLE stock_ledger (
    id INTEGER PRIMARY KEY,
    item_id INTEGER NOT NULL REFERENCES items(id),
    delta INTEGER NOT NULL
);
"""


def create_demo_db(path: Path) -> None:
    """Create a tiny synthetic inventory database at ``path``."""
    if path.exists():
        path.unlink()
    with sqlite3.connect(path) as conn:
        conn.executescript(SCHEMA)
        conn.executemany(
            "INSERT INTO vendors VALUES (?, ?)", [(1, "Vendor A"), (2, "Vendor B")]
        )
        conn.executemany(
            "INSERT INTO items VALUES (?, ?, ?, ?)",
            [(1, 1, "Notebook", 12), (2, 1, "Pen", 40), (3, 2, "Ruler", 7)],
        )
        conn.executemany(
            "INSERT INTO customers VALUES (?, ?)", [(1, "Customer X"), (2, "Customer Y")]
        )
        conn.executemany("INSERT INTO sales VALUES (?, ?, ?)", [(1, 1, 50000), (2, 2, 15000)])
        conn.executemany(
            "INSERT INTO sale_items VALUES (?, ?, ?, ?)", [(1, 1, 1, 2), (2, 2, 2, 3)]
        )
        conn.executemany(
            "INSERT INTO stock_ledger VALUES (?, ?, ?)", [(1, 1, -2), (2, 2, -3)]
        )


def table_counts(conn: sqlite3.Connection) -> dict[str, int]:
    tables = MASTER_TABLES + TRANSACTION_TABLES
    return {
        table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        for table in tables
    }


def verify(path: Path) -> dict:
    """Return counts plus integrity / foreign-key check results."""
    with sqlite3.connect(path) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        return {
            "counts": table_counts(conn),
            "stock_total": conn.execute(
                "SELECT COALESCE(SUM(stock), 0) FROM items"
            ).fetchone()[0],
            "integrity": conn.execute("PRAGMA integrity_check").fetchone()[0],
            "foreign_key_violations": len(
                conn.execute("PRAGMA foreign_key_check").fetchall()
            ),
        }


def clean_copy(source: Path, destination: Path) -> dict:
    """Copy ``source`` to ``destination`` and clean only the copy.

    Keeps vendors and items, resets item stock to 0, and empties every
    transactional table. Refuses to clean in place: source and destination
    must be different files, so the original always survives untouched.
    """
    if source.resolve() == destination.resolve():
        raise ValueError("refusing to clean in place; pass a different destination")
    if not source.exists():
        raise FileNotFoundError(source)

    shutil.copyfile(source, destination)
    with sqlite3.connect(destination) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        for table in TRANSACTION_TABLES:
            conn.execute(f"DELETE FROM {table}")
        conn.execute("UPDATE items SET stock = 0")
        conn.commit()
        conn.execute("VACUUM")

    report = verify(destination)
    problems = []
    if report["integrity"] != "ok":
        problems.append(f"integrity_check: {report['integrity']}")
    if report["foreign_key_violations"]:
        problems.append(f"{report['foreign_key_violations']} foreign-key violations")
    if report["stock_total"] != 0:
        problems.append(f"stock_total is {report['stock_total']}, expected 0")
    leftover = {t: report["counts"][t] for t in TRANSACTION_TABLES if report["counts"][t]}
    if leftover:
        problems.append(f"transactional rows left behind: {leftover}")
    if problems:
        raise RuntimeError("cleaned copy failed verification: " + "; ".join(problems))
    return report


def main() -> None:
    here = Path(__file__).parent
    demo = here / "demo.db"
    cleaned = here / "demo-cleaned.db"
    create_demo_db(demo)
    print("before:", verify(demo))
    print("after: ", clean_copy(demo, cleaned))
    print("original untouched:", verify(demo)["counts"])


if __name__ == "__main__":
    main()
