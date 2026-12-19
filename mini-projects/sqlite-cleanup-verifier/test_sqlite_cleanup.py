import sqlite3
import tempfile
import unittest
from pathlib import Path

from sqlite_cleanup import clean_copy, create_demo_db, verify


class CleanCopyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.source = self.dir / "source.db"
        self.cleaned = self.dir / "cleaned.db"
        create_demo_db(self.source)

    def tearDown(self):
        self.tmp.cleanup()

    def test_keeps_master_data_and_clears_transactions(self):
        report = clean_copy(self.source, self.cleaned)
        self.assertEqual(report["counts"]["vendors"], 2)
        self.assertEqual(report["counts"]["items"], 3)
        for table in ("customers", "sales", "sale_items", "stock_ledger"):
            self.assertEqual(report["counts"][table], 0, table)

    def test_stock_reset_and_checks_pass(self):
        report = clean_copy(self.source, self.cleaned)
        self.assertEqual(report["stock_total"], 0)
        self.assertEqual(report["integrity"], "ok")
        self.assertEqual(report["foreign_key_violations"], 0)

    def test_original_is_untouched(self):
        clean_copy(self.source, self.cleaned)
        original = verify(self.source)
        self.assertEqual(original["counts"]["sales"], 2)
        self.assertEqual(original["stock_total"], 59)

    def test_refuses_to_clean_in_place(self):
        with self.assertRaises(ValueError):
            clean_copy(self.source, self.source)

    def test_missing_source_raises(self):
        with self.assertRaises(FileNotFoundError):
            clean_copy(self.dir / "nope.db", self.cleaned)

    def test_item_vendor_links_survive(self):
        clean_copy(self.source, self.cleaned)
        with sqlite3.connect(self.cleaned) as conn:
            rows = conn.execute(
                "SELECT items.name, vendors.name FROM items "
                "JOIN vendors ON vendors.id = items.vendor_id ORDER BY items.id"
            ).fetchall()
        self.assertEqual(
            rows, [("Notebook", "Vendor A"), ("Pen", "Vendor A"), ("Ruler", "Vendor B")]
        )


if __name__ == "__main__":
    unittest.main()
