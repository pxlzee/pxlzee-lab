# SQLite Cleanup Verifier

Weekend mini-project, 19 December 2026.

## Goal

Practise a database pattern I needed for real work today, using only
synthetic data: give an inventory database a fresh start while keeping its
master data. Vendors and items survive, item stock resets to 0, and every
transactional table (customers, sales, sale items, stock ledger) is emptied —
but only on a **copy** of the file, never on the original. The cleaned copy
must then prove itself: row counts per table, total stock, SQLite
`integrity_check`, and `foreign_key_check` all verified before it is trusted.

## How to run

```bash
python3 sqlite_cleanup.py          # builds a synthetic demo DB and cleans a copy
python3 -m unittest -v             # 6 tests
```

No dependencies beyond the Python standard library (`sqlite3`, `shutil`).

## Result

```text
before: vendors 2, items 3, sales 2, sale_items 2, stock_ledger 2,
        customers 2, stock_total 59, integrity ok
after:  vendors 2, items 3, sales 0, sale_items 0, stock_ledger 0,
        customers 0, stock_total 0, integrity ok, 0 foreign-key violations
original untouched: all original rows still present
```

All 6 unit tests pass, including refusing to clean in place
(source == destination raises `ValueError`) and checking that item→vendor
links survive the cleanup.

## What I learned

- Delete order matters: transactional tables must be cleared children-first
  (`sale_items` before `sales` before `customers`) or foreign keys block the
  cleanup halfway through.
- "It ran without errors" is not verification. Counting rows, summing stock,
  and running `integrity_check` + `foreign_key_check` on the result is what
  makes a cleaned database safe to use.
- The safest cleanup API makes the dangerous thing impossible: this one
  refuses to operate in place, so the original file always survives as the
  fallback.
