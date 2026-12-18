"""Sobel edge detection from scratch, pure Python, no libraries.

A grayscale image is a list of rows; each row is a list of ints in
0..255. The Sobel operator estimates the image gradient by convolving
the image with two 3x3 kernels:

    Gx (vertical edges)        Gy (horizontal edges)
    -1  0  +1                  -1  -2  -1
    -2  0  +2                   0   0   0
    -1  0  +1                  +1  +2  +1

The edge strength at each pixel is sqrt(Gx^2 + Gy^2). Pixels whose
strength passes a threshold are marked as edges.

Border handling: out-of-image neighbours are treated as 0
(zero padding), so a bright object touching the border still
produces a gradient there.
"""

from __future__ import annotations

import math

Image = list[list[int]]
Kernel = list[list[int]]

SOBEL_X: Kernel = [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]]
SOBEL_Y: Kernel = [[-1, -2, -1], [0, 0, 0], [1, 2, 1]]


def _validate(image: Image) -> tuple[int, int]:
    """Return (height, width); raise ValueError for malformed images."""
    if not image or not image[0]:
        raise ValueError("image must have at least one row and one column")
    width = len(image[0])
    for row in image:
        if len(row) != width:
            raise ValueError("image rows must all have the same length")
        for pixel in row:
            if not isinstance(pixel, int) or not 0 <= pixel <= 255:
                raise ValueError("pixels must be ints in 0..255")
    return len(image), width


def convolve(image: Image, kernel: Kernel) -> list[list[int]]:
    """Convolve a grayscale image with a 3x3 kernel (zero padding).

    The kernel is applied as written (correlation-style, the way
    Sobel kernels are conventionally quoted), not flipped.
    """
    height, width = _validate(image)
    if len(kernel) != 3 or any(len(row) != 3 for row in kernel):
        raise ValueError("kernel must be 3x3")
    output: list[list[int]] = []
    for y in range(height):
        out_row: list[int] = []
        for x in range(width):
            total = 0
            for ky in range(3):
                for kx in range(3):
                    iy, ix = y + ky - 1, x + kx - 1
                    if 0 <= iy < height and 0 <= ix < width:
                        total += kernel[ky][kx] * image[iy][ix]
            out_row.append(total)
        output.append(out_row)
    return output


def gradient_magnitude(image: Image) -> list[list[float]]:
    """Edge strength sqrt(Gx^2 + Gy^2) at every pixel.

    For a full black-to-white step the Sobel response peaks at
    4 * 255 = 1020 along one axis, so magnitudes range 0..~1442.
    """
    gx = convolve(image, SOBEL_X)
    gy = convolve(image, SOBEL_Y)
    return [
        [math.hypot(gx[y][x], gy[y][x]) for x in range(len(image[0]))]
        for y in range(len(image))
    ]


def edge_map(image: Image, threshold: float = 200.0) -> list[list[int]]:
    """Binary edge map: 255 where gradient magnitude >= threshold."""
    if threshold < 0:
        raise ValueError("threshold must be non-negative")
    return [
        [255 if strength >= threshold else 0 for strength in row]
        for row in gradient_magnitude(image)
    ]


def to_ascii(image: Image) -> str:
    """Render a grayscale/binary image as ASCII ('#' bright, '.' dark)."""
    _validate(image)
    return "\n".join(
        "".join("#" if pixel >= 128 else "." for pixel in row) for row in image
    )


def demo_image(size: int = 12) -> Image:
    """A bright square on a dark background, centred in the frame."""
    image = [[0] * size for _ in range(size)]
    lo, hi = size // 4, size - size // 4
    for y in range(lo, hi):
        for x in range(lo, hi):
            image[y][x] = 255
    return image


if __name__ == "__main__":
    image = demo_image()
    edges = edge_map(image)
    print("Input (bright square on dark background):")
    print(to_ascii(image))
    print()
    print("Sobel edge map (threshold 200):")
    print(to_ascii(edges))
    magnitudes = gradient_magnitude(image)
    peak = max(max(row) for row in magnitudes)
    edge_pixels = sum(pixel == 255 for row in edges for pixel in row)
    print()
    print(f"Peak gradient magnitude: {peak:.1f}")
    print(f"Edge pixels: {edge_pixels} of {len(image) * len(image[0])}")
