import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from csv_summary import format_summary, main, summarize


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
        self.assertIn("median=1", text)

    def test_median_odd_and_even_counts(self):
        odd = summarize(
            [{"score": "30"}, {"score": "10"}, {"score": "20"}], ["score"]
        )["columns"]["score"]
        self.assertEqual(odd["median"], 20.0)
        even = summarize(
            [{"score": "10"}, {"score": "20"}, {"score": "30"}, {"score": "100"}],
            ["score"],
        )["columns"]["score"]
        # Median resists the 100 outlier that pulls the mean to 40.
        self.assertEqual(even["median"], 25.0)
        self.assertEqual(even["mean"], 40.0)

    def test_json_flag_outputs_parseable_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "data.csv"
            path.write_text("name,score\nAna,88\nBima,\n", encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = main(["csv_summary.py", "--json", str(path)])
        self.assertEqual(code, 0)
        summary = json.loads(out.getvalue())
        self.assertEqual(summary["rows"], 2)
        self.assertEqual(summary["columns"]["score"]["median"], 88.0)
        self.assertEqual(summary["columns"]["score"]["missing"], 1)


if __name__ == "__main__":
    unittest.main()
