import unittest

from otsu import (
    between_class_variance,
    binarize,
    class_statistics,
    demo_image,
    foreground_ratio,
    histogram,
    otsu_threshold,
    otsu_threshold_from_histogram,
    to_ascii,
)


class TestHistogram(unittest.TestCase):
    def test_counts_each_intensity_in_256_bins(self):
        hist = histogram([[0, 255], [255, 128]])
        self.assertEqual(len(hist), 256)
        self.assertEqual(hist[0], 1)
        self.assertEqual(hist[128], 1)
        self.assertEqual(hist[255], 2)
        self.assertEqual(sum(hist), 4)

    def test_empty_bins_are_zero(self):
        hist = histogram([[10, 10]])
        self.assertEqual(hist[10], 2)
        self.assertEqual(sum(1 for count in hist if count), 1)


class TestOtsuThreshold(unittest.TestCase):
    def test_bimodal_image_picks_smallest_threshold_on_plateau(self):
        # Every threshold in 50..199 splits the classes identically,
        # so the tie rule must return the smallest one.
        image = [[50, 50], [200, 200]]
        self.assertEqual(otsu_threshold(image), 50)

    def test_two_clusters_split_between_the_clusters(self):
        image = [[40, 50, 200, 210], [45, 55, 195, 205]]
        threshold = otsu_threshold(image)
        self.assertGreaterEqual(threshold, 55)
        self.assertLess(threshold, 195)

    def test_uniform_image_returns_its_single_intensity(self):
        self.assertEqual(otsu_threshold([[128, 128], [128, 128]]), 128)
        self.assertEqual(otsu_threshold([[0]]), 0)
        self.assertEqual(otsu_threshold([[255, 255]]), 255)

    def test_threshold_from_histogram_matches_image(self):
        image = demo_image()
        self.assertEqual(
            otsu_threshold_from_histogram(histogram(image)),
            otsu_threshold(image),
        )

    def test_demo_image_threshold_separates_disc_from_background(self):
        # Background wobbles around 45 (37..53), disc around 205.
        self.assertEqual(otsu_threshold(demo_image()), 53)

    def test_between_class_variance_matches_hand_calculation(self):
        hist = [0] * 256
        hist[50] = 2
        hist[200] = 2
        # w_dark = w_bright = 0.5, means 50 and 200:
        # 0.5 * 0.5 * (50 - 200) ** 2 = 5625
        self.assertAlmostEqual(between_class_variance(hist, 50), 5625.0)

    def test_between_class_variance_is_zero_for_empty_class(self):
        hist = [0] * 256
        hist[50] = 2
        hist[200] = 2
        self.assertEqual(between_class_variance(hist, 49), 0.0)
        self.assertEqual(between_class_variance(hist, 200), 0.0)


class TestBinarize(unittest.TestCase):
    def test_auto_threshold_marks_bright_class_as_foreground(self):
        image = [[50, 200], [200, 50]]
        self.assertEqual(binarize(image), [[0, 255], [255, 0]])

    def test_manual_threshold(self):
        image = [[10, 100], [150, 250]]
        self.assertEqual(binarize(image, threshold=100), [[0, 0], [255, 255]])

    def test_invert_swaps_output_values(self):
        image = [[50, 200], [200, 50]]
        self.assertEqual(
            binarize(image, invert=True), [[255, 0], [0, 255]]
        )

    def test_pixel_equal_to_threshold_is_dark(self):
        self.assertEqual(binarize([[100]], threshold=100), [[0]])


class TestClassStatisticsAndRatio(unittest.TestCase):
    def test_counts_and_means(self):
        stats = class_statistics([[50, 200], [50, 200]], threshold=50)
        self.assertEqual(stats.dark_count, 2)
        self.assertEqual(stats.bright_count, 2)
        self.assertAlmostEqual(stats.dark_mean, 50.0)
        self.assertAlmostEqual(stats.bright_mean, 200.0)

    def test_empty_bright_class_has_zero_mean(self):
        stats = class_statistics([[10, 20]], threshold=255)
        self.assertEqual(stats.bright_count, 0)
        self.assertEqual(stats.bright_mean, 0.0)

    def test_foreground_ratio(self):
        self.assertAlmostEqual(foreground_ratio([[255, 0], [255, 255]]), 0.75)
        self.assertEqual(foreground_ratio([[0, 0]]), 0.0)
        self.assertEqual(foreground_ratio([[255, 255]]), 1.0)

    def test_demo_foreground_ratio(self):
        binary = binarize(demo_image())
        self.assertAlmostEqual(foreground_ratio(binary), 88 / 256)

    def test_to_ascii(self):
        self.assertEqual(to_ascii([[0, 255], [200, 10]]), ".#\n#.")


class TestErrors(unittest.TestCase):
    def test_empty_and_ragged_images_are_rejected(self):
        for image in ([], [[]], [[1, 2], [3]]):
            with self.assertRaises(ValueError):
                histogram(image)

    def test_pixels_outside_0_to_255_are_rejected(self):
        for image in ([[-1]], [[256]], [[1.5]], [[True]]):
            with self.assertRaises(ValueError):
                otsu_threshold(image)

    def test_invalid_histograms_are_rejected(self):
        with self.assertRaises(ValueError):
            otsu_threshold_from_histogram([0] * 255)
        with self.assertRaises(ValueError):
            otsu_threshold_from_histogram([0] * 256)
        negative = [0] * 256
        negative[10] = -1
        with self.assertRaises(ValueError):
            otsu_threshold_from_histogram(negative)

    def test_invalid_thresholds_are_rejected(self):
        hist = histogram([[50, 200]])
        for threshold in (-1, 256, 1.5, True):
            with self.assertRaises(ValueError):
                between_class_variance(hist, threshold)
            with self.assertRaises(ValueError):
                class_statistics([[50, 200]], threshold)
            with self.assertRaises(ValueError):
                binarize([[50, 200]], threshold=threshold)

    def test_demo_image_rejects_tiny_size(self):
        with self.assertRaises(ValueError):
            demo_image(size=3)


if __name__ == "__main__":
    unittest.main()
