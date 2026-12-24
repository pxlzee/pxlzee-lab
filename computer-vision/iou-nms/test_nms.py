import unittest

from nms import Detection, intersection_area, iou, non_max_suppression


def box(x_min, y_min, x_max, y_max, label="object", score=1.0):
    return Detection(x_min, y_min, x_max, y_max, label=label, score=score)


class TestIou(unittest.TestCase):
    def test_identical_boxes_have_iou_one(self):
        a = box(0, 0, 10, 10)
        self.assertEqual(iou(a, a), 1.0)

    def test_disjoint_boxes_have_iou_zero(self):
        self.assertEqual(iou(box(0, 0, 10, 10), box(20, 20, 30, 30)), 0.0)

    def test_boxes_touching_at_an_edge_do_not_overlap(self):
        a = box(0, 0, 10, 10)
        b = box(10, 0, 20, 10)  # shares only the edge x=10
        self.assertEqual(intersection_area(a, b), 0.0)
        self.assertEqual(iou(a, b), 0.0)

    def test_partial_overlap_known_value(self):
        # Intersection 5x10=50, union 100+100-50=150, IoU = 1/3.
        a = box(0, 0, 10, 10)
        b = box(5, 0, 15, 10)
        self.assertAlmostEqual(iou(a, b), 1 / 3)

    def test_contained_box_iou_is_area_ratio(self):
        # Small box fully inside: intersection = its area (4),
        # union = the big box's area (100).
        a = box(0, 0, 10, 10)
        b = box(2, 2, 4, 4)
        self.assertAlmostEqual(iou(a, b), 0.04)

    def test_iou_is_symmetric(self):
        a = box(0, 0, 12, 8)
        b = box(4, 3, 16, 11)
        self.assertEqual(iou(a, b), iou(b, a))


class TestNonMaxSuppression(unittest.TestCase):
    def test_empty_input_gives_empty_output(self):
        self.assertEqual(non_max_suppression([]), [])

    def test_keeps_highest_score_and_suppresses_duplicate(self):
        weak = box(1, 1, 11, 11, score=0.60)
        strong = box(0, 0, 10, 10, score=0.95)
        kept = non_max_suppression([weak, strong], iou_threshold=0.5)
        self.assertEqual(kept, [strong])

    def test_separate_boxes_both_survive(self):
        a = box(0, 0, 10, 10, score=0.9)
        b = box(100, 100, 110, 110, score=0.8)
        self.assertEqual(non_max_suppression([a, b]), [a, b])

    def test_overlap_at_exactly_threshold_is_kept(self):
        # IoU here is exactly 1/3; suppression is strict (>), so a
        # threshold of 1/3 keeps both boxes.
        a = box(0, 0, 10, 10, score=0.9)
        b = box(5, 0, 15, 10, score=0.8)
        self.assertEqual(non_max_suppression([a, b], iou_threshold=1 / 3), [a, b])
        self.assertEqual(non_max_suppression([a, b], iou_threshold=0.3), [a])

    def test_class_aware_keeps_overlapping_different_labels(self):
        cat = box(0, 0, 100, 100, label="cat", score=0.92)
        dog = box(10, 10, 110, 110, label="dog", score=0.88)
        self.assertGreater(iou(cat, dog), 0.5)  # they really do overlap
        self.assertEqual(non_max_suppression([cat, dog], class_aware=True),
                         [cat, dog])
        self.assertEqual(non_max_suppression([cat, dog], class_aware=False),
                         [cat])

    def test_result_is_in_descending_score_order(self):
        boxes = [
            box(0, 0, 10, 10, score=0.50),
            box(50, 50, 60, 60, score=0.99),
            box(100, 100, 110, 110, score=0.75),
        ]
        kept = non_max_suppression(boxes)
        self.assertEqual([d.score for d in kept], [0.99, 0.75, 0.50])

    def test_equal_scores_keep_input_order(self):
        first = box(0, 0, 10, 10, score=0.80)
        second = box(50, 50, 60, 60, score=0.80)
        self.assertEqual(non_max_suppression([first, second]), [first, second])


class TestValidation(unittest.TestCase):
    def test_degenerate_box_is_rejected(self):
        with self.assertRaises(ValueError):
            box(10, 0, 10, 10)  # zero width
        with self.assertRaises(ValueError):
            box(0, 10, 10, 0)  # inverted y

    def test_score_out_of_range_is_rejected(self):
        with self.assertRaises(ValueError):
            box(0, 0, 10, 10, score=1.5)

    def test_threshold_out_of_range_is_rejected(self):
        with self.assertRaises(ValueError):
            non_max_suppression([], iou_threshold=1.5)


if __name__ == "__main__":
    unittest.main()
