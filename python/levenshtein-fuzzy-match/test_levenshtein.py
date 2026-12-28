import unittest

from levenshtein import best_matches, levenshtein, similarity


class TestLevenshtein(unittest.TestCase):
    def test_identical_strings(self):
        self.assertEqual(levenshtein("sate", "sate"), 0)

    def test_empty_strings(self):
        self.assertEqual(levenshtein("", ""), 0)
        self.assertEqual(levenshtein("", "abc"), 3)
        self.assertEqual(levenshtein("abc", ""), 3)

    def test_single_substitution(self):
        self.assertEqual(levenshtein("sate ayam", "sate ayan"), 1)

    def test_single_insertion_and_deletion(self):
        self.assertEqual(levenshtein("bakso", "baksoo"), 1)
        self.assertEqual(levenshtein("baksoo", "bakso"), 1)

    def test_transposition_costs_two(self):
        # Plain Levenshtein has no transposition operation, so a
        # swapped pair costs two substitutions (or delete + insert).
        self.assertEqual(levenshtein("goreng", "gorneg"), 2)

    def test_classic_examples(self):
        self.assertEqual(levenshtein("kitten", "sitting"), 3)
        self.assertEqual(levenshtein("flaw", "lawn"), 2)

    def test_symmetric(self):
        self.assertEqual(levenshtein("rendang", "rendnag"),
                         levenshtein("rendnag", "rendang"))

    def test_completely_different(self):
        self.assertEqual(levenshtein("abc", "xyz"), 3)


class TestSimilarity(unittest.TestCase):
    def test_identical_is_one(self):
        self.assertEqual(similarity("soto", "soto"), 1.0)

    def test_both_empty_is_one(self):
        self.assertEqual(similarity("", ""), 1.0)

    def test_one_empty_is_zero(self):
        self.assertEqual(similarity("", "soto"), 0.0)

    def test_one_edit_in_nine_chars(self):
        self.assertAlmostEqual(similarity("sate ayam", "sate ayan"), 8 / 9)


class TestBestMatches(unittest.TestCase):
    MENU = ["nasi goreng", "mie goreng", "sate ayam", "soto ayam",
            "rendang sapi", "gado gado", "bakso sapi", "ayam geprek"]

    def test_typo_finds_intended_item_first(self):
        result = best_matches("sate ayan", self.MENU)
        self.assertEqual(result[0][0], "sate ayam")
        self.assertAlmostEqual(result[0][1], 8 / 9)

    def test_case_and_whitespace_insensitive(self):
        result = best_matches("  SATE   Ayam ", self.MENU)
        self.assertEqual(result[0], ("sate ayam", 1.0))

    def test_threshold_filters_weak_matches(self):
        result = best_matches("pizza", self.MENU, threshold=0.6)
        self.assertEqual(result, [])

    def test_limit_is_respected(self):
        result = best_matches("ayam", self.MENU, threshold=0.3, limit=2)
        self.assertEqual(len(result), 2)

    def test_sorted_best_first(self):
        result = best_matches("goreng", self.MENU, threshold=0.3, limit=8)
        scores = [score for _, score in result]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_invalid_arguments(self):
        with self.assertRaises(ValueError):
            best_matches("sate", self.MENU, threshold=1.5)
        with self.assertRaises(ValueError):
            best_matches("sate", self.MENU, limit=0)


if __name__ == "__main__":
    unittest.main()
