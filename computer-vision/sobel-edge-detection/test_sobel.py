import unittest

from sobel import (
    SOBEL_X,
    SOBEL_Y,
    convolve,
    demo_image,
    edge_map,
    gradient_magnitude,
    to_ascii,
)


class TestConvolve(unittest.TestCase):
    def test_identity_kernel_returns_image(self):
        image = [[0, 10, 20], [30, 40, 50], [60, 70, 80]]
        identity = [[0, 0, 0], [0, 1, 0], [0, 0, 0]]
        self.assertEqual(convolve(image, identity), image)

    def test_uniform_image_has_zero_gradient(self):
        image = [[128] * 5 for _ in range(5)]
        # Interior pixels see no change in any direction.
        self.assertEqual(convolve(image, SOBEL_X)[2][2], 0)
        self.assertEqual(convolve(image, SOBEL_Y)[2][2], 0)

    def test_rejects_non_3x3_kernel(self):
        with self.assertRaises(ValueError):
            convolve([[0, 0], [0, 0]], [[1, 0], [0, 1]])


class TestSobelGradients(unittest.TestCase):
    def test_vertical_edge_responds_on_gx_not_gy(self):
        # Left half black, right half white: a vertical boundary.
        image = [[0, 0, 255, 255] for _ in range(4)]
        gx = convolve(image, SOBEL_X)
        gy = convolve(image, SOBEL_Y)
        # At the boundary columns the x-gradient is maximal: 4 * 255.
        self.assertEqual(gx[1][1], 1020)
        self.assertEqual(gx[1][2], 1020)
        self.assertEqual(gy[1][1], 0)
        self.assertEqual(gy[1][2], 0)

    def test_horizontal_edge_responds_on_gy_not_gx(self):
        image = [[0] * 4, [0] * 4, [255] * 4, [255] * 4]
        gx = convolve(image, SOBEL_X)
        gy = convolve(image, SOBEL_Y)
        self.assertEqual(gy[1][1], 1020)
        self.assertEqual(gy[2][1], 1020)
        self.assertEqual(gx[1][1], 0)

    def test_reversed_edge_flips_sign_but_not_magnitude(self):
        dark_to_bright = [[0, 0, 255, 255] for _ in range(4)]
        bright_to_dark = [[255, 255, 0, 0] for _ in range(4)]
        self.assertEqual(convolve(bright_to_dark, SOBEL_X)[1][1], -1020)
        self.assertAlmostEqual(
            gradient_magnitude(dark_to_bright)[1][1],
            gradient_magnitude(bright_to_dark)[1][1],
        )


class TestEdgeMap(unittest.TestCase):
    def test_square_outline_is_detected_interior_is_not(self):
        edges = edge_map(demo_image(12))
        # Centre of the square is flat white: no edge.
        self.assertEqual(edges[6][6], 0)
        # Corner of the image is flat black: no edge.
        self.assertEqual(edges[0][0], 0)
        # Pixels straddling the square boundary are edges.
        self.assertEqual(edges[6][2], 255)
        self.assertEqual(edges[6][3], 255)
        self.assertEqual(edges[2][6], 255)

    def test_high_threshold_suppresses_all_edges(self):
        # Max possible magnitude is ~1442, so 2000 keeps nothing.
        edges = edge_map(demo_image(12), threshold=2000)
        self.assertTrue(all(pixel == 0 for row in edges for pixel in row))

    def test_negative_threshold_rejected(self):
        with self.assertRaises(ValueError):
            edge_map(demo_image(4), threshold=-1)


class TestValidationAndAscii(unittest.TestCase):
    def test_ragged_image_rejected(self):
        with self.assertRaises(ValueError):
            convolve([[0, 1], [0]], SOBEL_X)

    def test_out_of_range_pixel_rejected(self):
        with self.assertRaises(ValueError):
            convolve([[0, 256], [0, 0]], SOBEL_X)

    def test_empty_image_rejected(self):
        with self.assertRaises(ValueError):
            convolve([], SOBEL_X)

    def test_ascii_rendering(self):
        self.assertEqual(to_ascii([[0, 255], [255, 0]]), ".#\n#.")


if __name__ == "__main__":
    unittest.main()
