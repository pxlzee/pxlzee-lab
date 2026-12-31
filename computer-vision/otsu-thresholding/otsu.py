"""Otsu thresholding from scratch, pure Python, no libraries.

A grayscale image is a list of rows; each row is a list of ints in
0..255. Binarizing such an image needs a threshold, and picking one
by hand (like the fixed 200 in the Sobel experiment) breaks as soon
as the lighting changes.

Otsu's method (1979) picks the threshold automatically. For every
candidate threshold t it splits the pixels into a dark class
(<= t) and a bright class (> t) and scores the split by the
between-class variance:

    score(t) = w_dark * w_bright * (mean_dark - mean_bright) ** 2

where w is each class's share of the pixels. The best threshold is
the one that makes the two classes as separated as possible while
both still hold a meaningful share of the image. Everything is
computed from the 256-bin histogram, so the search is O(256) no
matter how large the image is.

Ties: when a range of thresholds scores equally (common when the
histogram has an empty valley between two peaks), the smallest such
threshold is returned. A uniform image has no meaningful split, so
its single intensity is returned as the threshold.
"""

from __future__ import annotations

from dataclasses import dataclass

Image = list[list[int]]

LEVELS = 256


@dataclass(frozen=True)
class ClassStatistics:
    """Pixel counts and mean intensity of the two classes at a threshold."""

    threshold: int
    dark_count: int
    bright_count: int
    dark_mean: float
    bright_mean: float


def _validate(image: Image) -> tuple[int, int]:
    """Return (height, width); raise ValueError for malformed images."""
    if not image or not image[0]:
        raise ValueError("image must have at least one row and one column")
    width = len(image[0])
    for row in image:
        if len(row) != width:
            raise ValueError("image rows must all have the same length")
        for pixel in row:
            if isinstance(pixel, bool) or not isinstance(pixel, int):
                raise ValueError("pixels must be ints in 0..255")
            if not 0 <= pixel < LEVELS:
                raise ValueError("pixels must be ints in 0..255")
    return len(image), width


def _validate_histogram(hist: list[int]) -> int:
    """Return the total pixel count; raise ValueError if malformed."""
    if len(hist) != LEVELS:
        raise ValueError("histogram must have exactly 256 bins")
    for count in hist:
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise ValueError("histogram bins must be non-negative ints")
    total = sum(hist)
    if total == 0:
        raise ValueError("histogram must contain at least one pixel")
    return total


def histogram(image: Image) -> list[int]:
    """256-bin intensity histogram of a grayscale image."""
    _validate(image)
    hist = [0] * LEVELS
    for row in image:
        for pixel in row:
            hist[pixel] += 1
    return hist


def between_class_variance(hist: list[int], threshold: int) -> float:
    """Otsu score of one candidate threshold, from a histogram.

    Returns 0.0 when either class is empty, since a split that puts
    every pixel on one side separates nothing.
    """
    total = _validate_histogram(hist)
    if isinstance(threshold, bool) or not isinstance(threshold, int):
        raise ValueError("threshold must be an int in 0..255")
    if not 0 <= threshold < LEVELS:
        raise ValueError("threshold must be an int in 0..255")

    dark_count = sum(hist[: threshold + 1])
    bright_count = total - dark_count
    if dark_count == 0 or bright_count == 0:
        return 0.0

    dark_sum = sum(level * hist[level] for level in range(threshold + 1))
    total_sum = sum(level * hist[level] for level in range(LEVELS))
    dark_mean = dark_sum / dark_count
    bright_mean = (total_sum - dark_sum) / bright_count

    w_dark = dark_count / total
    w_bright = bright_count / total
    return w_dark * w_bright * (dark_mean - bright_mean) ** 2


def otsu_threshold_from_histogram(hist: list[int]) -> int:
    """Best Otsu threshold for a 256-bin histogram.

    Single pass with running sums: each candidate reuses the dark
    class totals of the previous one instead of rescanning the bins.
    """
    total = _validate_histogram(hist)
    occupied = [level for level in range(LEVELS) if hist[level]]
    if len(occupied) == 1:
        # Uniform image: no split separates anything.
        return occupied[0]
    total_sum = sum(level * hist[level] for level in range(LEVELS))

    best_threshold = 0
    best_score = -1.0
    dark_count = 0
    dark_sum = 0
    for threshold in range(LEVELS):
        dark_count += hist[threshold]
        dark_sum += threshold * hist[threshold]
        bright_count = total - dark_count
        if dark_count == 0 or bright_count == 0:
            score = 0.0
        else:
            dark_mean = dark_sum / dark_count
            bright_mean = (total_sum - dark_sum) / bright_count
            w_dark = dark_count / total
            w_bright = bright_count / total
            score = w_dark * w_bright * (dark_mean - bright_mean) ** 2
        # Strictly greater keeps the smallest threshold on a tie.
        if score > best_score:
            best_score = score
            best_threshold = threshold
    return best_threshold


def otsu_threshold(image: Image) -> int:
    """Best Otsu threshold for a grayscale image."""
    return otsu_threshold_from_histogram(histogram(image))


def class_statistics(image: Image, threshold: int) -> ClassStatistics:
    """Counts and mean intensity of the dark/bright classes at threshold."""
    _validate(image)
    if isinstance(threshold, bool) or not isinstance(threshold, int):
        raise ValueError("threshold must be an int in 0..255")
    if not 0 <= threshold < LEVELS:
        raise ValueError("threshold must be an int in 0..255")

    dark_count = bright_count = 0
    dark_sum = bright_sum = 0
    for row in image:
        for pixel in row:
            if pixel <= threshold:
                dark_count += 1
                dark_sum += pixel
            else:
                bright_count += 1
                bright_sum += pixel
    return ClassStatistics(
        threshold=threshold,
        dark_count=dark_count,
        bright_count=bright_count,
        dark_mean=dark_sum / dark_count if dark_count else 0.0,
        bright_mean=bright_sum / bright_count if bright_count else 0.0,
    )


def binarize(
    image: Image, threshold: int | None = None, invert: bool = False
) -> Image:
    """Binary image: 255 for bright-class pixels, 0 for dark ones.

    With threshold=None the Otsu threshold is chosen automatically.
    invert=True swaps the two output values, for dark objects on a
    bright background.
    """
    _validate(image)
    if threshold is None:
        threshold = otsu_threshold(image)
    elif isinstance(threshold, bool) or not isinstance(threshold, int):
        raise ValueError("threshold must be an int in 0..255")
    elif not 0 <= threshold < LEVELS:
        raise ValueError("threshold must be an int in 0..255")

    foreground, background = (0, 255) if invert else (255, 0)
    return [
        [foreground if pixel > threshold else background for pixel in row]
        for row in image
    ]


def foreground_ratio(binary: Image) -> float:
    """Share of 255 pixels in a binary image, in 0.0..1.0."""
    height, width = _validate(binary)
    bright = sum(pixel == 255 for row in binary for pixel in row)
    return bright / (height * width)


def to_ascii(image: Image) -> str:
    """Render a grayscale/binary image as ASCII ('#' bright, '.' dark)."""
    _validate(image)
    return "\n".join(
        "".join("#" if pixel >= 128 else "." for pixel in row) for row in image
    )


def demo_image(size: int = 16) -> Image:
    """Synthetic scene: a bright disc on a dark background.

    Intensities wobble deterministically around 45 (background) and
    205 (disc) so the histogram has two realistic peaks instead of
    two single spikes.
    """
    if size < 4:
        raise ValueError("size must be at least 4")
    centre = (size - 1) / 2
    radius = size / 3
    image: Image = []
    for y in range(size):
        row: list[int] = []
        for x in range(size):
            wobble = ((x * 7 + y * 13) % 17) - 8
            inside = (x - centre) ** 2 + (y - centre) ** 2 <= radius**2
            row.append((205 if inside else 45) + wobble)
        image.append(row)
    return image


if __name__ == "__main__":
    image = demo_image()
    threshold = otsu_threshold(image)
    binary = binarize(image, threshold)
    stats = class_statistics(image, threshold)

    print("Synthetic grayscale scene (bright disc, dark background):")
    print(to_ascii(image))
    print()
    print(f"Otsu threshold: {threshold} (no hand-picked value)")
    print(
        f"Dark class:   {stats.dark_count} pixels, "
        f"mean intensity {stats.dark_mean:.1f}"
    )
    print(
        f"Bright class: {stats.bright_count} pixels, "
        f"mean intensity {stats.bright_mean:.1f}"
    )
    print()
    print("Binarized:")
    print(to_ascii(binary))
    print()
    print(f"Foreground ratio: {foreground_ratio(binary):.1%}")
