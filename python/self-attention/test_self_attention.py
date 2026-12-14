"""Tests for self_attention.py — run with: python3 -m unittest -v"""

import math
import unittest

from self_attention import (
    attention_weights,
    scaled_dot_product_attention,
    softmax,
)


class SoftmaxTest(unittest.TestCase):
    def test_probabilities_sum_to_one(self):
        self.assertAlmostEqual(sum(softmax([1.0, 2.0, 3.0])), 1.0)

    def test_large_scores_do_not_overflow(self):
        # Without subtracting the max, exp(1000) would overflow.
        result = softmax([1000.0, 1001.0])
        self.assertAlmostEqual(sum(result), 1.0)
        self.assertGreater(result[1], result[0])

    def test_empty_scores_rejected(self):
        with self.assertRaises(ValueError):
            softmax([])


class AttentionTest(unittest.TestCase):
    def setUp(self):
        self.embeddings = [[1.0, 0.1], [0.9, 0.2], [0.1, 1.0]]

    def test_weight_rows_sum_to_one(self):
        weights = attention_weights(self.embeddings, self.embeddings)
        for row in weights:
            self.assertAlmostEqual(sum(row), 1.0)

    def test_similar_tokens_attend_more(self):
        weights = attention_weights(self.embeddings, self.embeddings)
        # "cat" (row 0) should attend to "dog" (col 1) more than "sleeps".
        self.assertGreater(weights[0][1], weights[0][2])

    def test_output_shape_matches_values(self):
        values = [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0], [7.0, 8.0, 9.0]]
        output, _ = scaled_dot_product_attention(
            self.embeddings, self.embeddings, values
        )
        self.assertEqual(len(output), 3)
        self.assertTrue(all(len(row) == 3 for row in output))

    def test_single_token_attends_fully_to_itself(self):
        output, weights = scaled_dot_product_attention(
            [[0.5, -0.5]], [[0.5, -0.5]], [[3.0, 4.0]]
        )
        self.assertEqual(weights, [[1.0]])
        self.assertEqual(output, [[3.0, 4.0]])

    def test_causal_mask_blocks_future_tokens(self):
        weights = attention_weights(
            self.embeddings, self.embeddings, causal=True
        )
        self.assertEqual(weights[0][1], 0.0)
        self.assertEqual(weights[0][2], 0.0)
        self.assertEqual(weights[1][2], 0.0)
        for row in weights:
            self.assertAlmostEqual(sum(row), 1.0)

    def test_scaling_by_sqrt_d_k(self):
        # q.k = 4 with d_k = 4, so the scaled score must be 4 / 2 = 2.
        queries = [[1.0, 1.0, 1.0, 1.0]]
        keys = [[1.0, 1.0, 1.0, 1.0], [0.0, 0.0, 0.0, 0.0]]
        weights = attention_weights(queries, keys)
        expected = math.exp(2.0) / (math.exp(2.0) + 1.0)
        self.assertAlmostEqual(weights[0][0], expected)

    def test_dimension_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            attention_weights([[1.0, 2.0]], [[1.0, 2.0, 3.0]])
        with self.assertRaises(ValueError):
            scaled_dot_product_attention(
                [[1.0]], [[1.0], [2.0]], [[1.0]]
            )


if __name__ == "__main__":
    unittest.main()
