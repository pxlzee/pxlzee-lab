import unittest

from csv_summary import format_summary, summarize


class SummarizeTests(unittest.TestCase):
    def test_numeric_column_stats(self):
        rows = [{"score": "10"}, {"score": "20"}, {"score": "30"}]
        col = summarize(rows, ["score"])["columns"]["score"]
        self.assertEqual(col["type"], "numeric")
        self.assertEqual((col["min"], col["max"], col["mean"]), (10.0, 30.0, 20.0))

    def test_missing_values_are_counted_not_averaged(self):
        rows = [{"score": "10"}, {"score": ""}, {"score": "  "}]
        col = summarize(rows, ["score"])["columns"]["score"]
        self.assertEqual((col["present"], col["missing"]), (1, 2))
        self.assertEqual(col["mean"], 10.0)

    def test_one_label_makes_column_text(self):
        rows = [{"score": "10"}, {"score": "absent"}]
        col = summarize(rows, ["score"])["columns"]["score"]
        self.assertEqual(col["type"], "text")
        self.assertNotIn("mean", col)

    def test_empty_column_is_text_with_all_missing(self):
        col = summarize([{"note": ""}], ["note"])["columns"]["note"]
        self.assertEqual((col["type"], col["present"], col["missing"]), ("text", 0, 1))

    def test_format_includes_row_count(self):
        text = format_summary(summarize([{"a": "1"}], ["a"]))
        self.assertIn("Rows: 1", text)
        self.assertIn("mean=1.00", text)


if __name__ == "__main__":
    unittest.main()
