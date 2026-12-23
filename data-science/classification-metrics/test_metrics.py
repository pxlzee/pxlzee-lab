import unittest

from metrics import (
    accuracy,
    confusion_matrix,
    format_report,
    macro_average,
    per_class_scores,
)


class TestConfusionMatrix(unittest.TestCase):
    def test_counts_rows_true_cols_predicted(self):
        labels, matrix = confusion_matrix(
            ["cat", "cat", "dog", "dog"], ["cat", "dog", "dog", "dog"]
        )
        self.assertEqual(labels, ["cat", "dog"])
        self.assertEqual(matrix, [[1, 1], [0, 2]])

    def test_label_only_in_predictions_still_appears(self):
        labels, matrix = confusion_matrix(["a", "a"], ["a", "b"])
        self.assertEqual(labels, ["a", "b"])
        self.assertEqual(matrix, [[1, 1], [0, 0]])

    def test_explicit_label_order_is_respected(self):
        labels, matrix = confusion_matrix(
            ["dog", "cat"], ["dog", "dog"], labels=["dog", "cat"]
        )
        self.assertEqual(labels, ["dog", "cat"])
        self.assertEqual(matrix, [[1, 0], [1, 0]])


class TestScores(unittest.TestCase):
    def setUp(self):
        # cat: tp=1 fp=0 fn=1 ; dog: tp=2 fp=1 fn=0
        self.y_true = ["cat", "cat", "dog", "dog"]
        self.y_pred = ["cat", "dog", "dog", "dog"]

    def test_accuracy(self):
        self.assertEqual(accuracy(self.y_true, self.y_pred), 0.75)

    def test_per_class_precision_recall_f1(self):
        scores = per_class_scores(self.y_true, self.y_pred)
        self.assertEqual(scores["cat"]["precision"], 1.0)
        self.assertEqual(scores["cat"]["recall"], 0.5)
        self.assertAlmostEqual(scores["cat"]["f1"], 2 / 3)
        self.assertAlmostEqual(scores["dog"]["precision"], 2 / 3)
        self.assertEqual(scores["dog"]["recall"], 1.0)
        self.assertEqual(scores["cat"]["support"], 2)

    def test_macro_average_weights_classes_equally(self):
        macro = macro_average(self.y_true, self.y_pred)
        self.assertAlmostEqual(macro["precision"], (1.0 + 2 / 3) / 2)
        self.assertAlmostEqual(macro["recall"], 0.75)
        self.assertAlmostEqual(macro["f1"], (2 / 3 + 0.8) / 2)

    def test_perfect_predictions_score_one(self):
        y = ["a", "b", "c", "a"]
        self.assertEqual(accuracy(y, y), 1.0)
        self.assertEqual(macro_average(y, y)["f1"], 1.0)

    def test_never_predicted_class_scores_zero_not_crash(self):
        scores = per_class_scores(["a", "b"], ["a", "a"])
        self.assertEqual(scores["b"]["precision"], 0.0)
        self.assertEqual(scores["b"]["recall"], 0.0)
        self.assertEqual(scores["b"]["f1"], 0.0)


class TestValidation(unittest.TestCase):
    def test_length_mismatch_raises(self):
        with self.assertRaises(ValueError):
            accuracy(["a"], ["a", "b"])

    def test_empty_input_raises(self):
        with self.assertRaises(ValueError):
            confusion_matrix([], [])

    def test_unknown_label_in_explicit_list_raises(self):
        with self.assertRaises(ValueError):
            confusion_matrix(["a"], ["b"], labels=["a"])


class TestReport(unittest.TestCase):
    def test_report_mentions_accuracy_and_labels(self):
        report = format_report(["pos", "neg"], ["pos", "pos"])
        self.assertIn("accuracy: 0.500", report)
        self.assertIn("pos", report)
        self.assertIn("macro", report)


if __name__ == "__main__":
    unittest.main()
