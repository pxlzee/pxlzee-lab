# Otsu thresholding from scratch

Thursday computer-vision entry, 2026-12-31.

## Goal

Binarizing a grayscale image needs a threshold, and the fixed value I
hand-picked in the Sobel experiment breaks as soon as the lighting
changes. Otsu's method (1979) picks the threshold automatically from
the image itself. This is a small pure-Python implementation
(standard library only, Python 3.9+) so the choice stops being magic:
a grayscale image is just a list of rows of ints in 0..255.

## How it works

- `otsu.py` — `histogram()` builds the 256-bin intensity histogram.
  For every candidate threshold `t`, the pixels split into a dark
  class (`<= t`) and a bright class (`> t`), scored by the
  between-class variance
  `w_dark * w_bright * (mean_dark - mean_bright) ** 2`, where `w` is
  each class's share of the pixels. `otsu_threshold()` returns the
  `t` with the highest score; `otsu_threshold_from_histogram()` does
  the same from a histogram in a single pass with running sums, so
  the search is O(256) no matter how large the image is.
- Ties: when a range of thresholds scores equally — common when the
  histogram has an empty valley between two peaks — the smallest such
  threshold wins. A uniform image has no meaningful split, so its
  single intensity is returned.
- `binarize()` outputs 255 for bright-class pixels and 0 for dark
  ones, choosing the Otsu threshold automatically when none is given;
  `invert=True` swaps the values for dark objects on a bright
  background. `class_statistics()` reports each class's pixel count
  and mean intensity, `foreground_ratio()` the share of 255 pixels,
  and `to_ascii()` renders an image as `#`/`.` text.
- The demo in `__main__` builds a synthetic 16×16 scene — a bright
  disc (intensities wobbling around 205) on a dark background
  (around 45) — and binarizes it. All data here is made up.

## Run it

No installation needed — standard library only.

```sh
python3 otsu.py                         # demo: threshold + binarize
python3 -m unittest test_otsu -v        # 23 tests
```

## Result

23 tests pass. They cover the histogram (256 bins, empty bins zero),
between-class variance against a hand calculation and zero for an
empty class, the threshold on a bimodal image (including the
smallest-on-plateau tie rule), two clusters splitting between the
clusters, a uniform image returning its single intensity,
binarization with automatic/manual threshold and invert, class
statistics, foreground ratio, ASCII rendering, and error cases
(empty or ragged images, pixels outside 0..255, invalid histograms
and thresholds).

Demo output: Otsu picks threshold 53 with no hand-picked value. The
dark class holds 168 pixels with mean intensity 45.0, the bright
class 88 pixels with mean 205.0, and the binarized disc is recovered
cleanly with a foreground ratio of 34.4% (88/256).

## Lesson

The score rewards two things at once: classes whose means are far
apart, and classes that both hold a meaningful share of the image —
that is why the weights multiply the squared mean difference. A
threshold at the very edge separates the means but leaves one class
nearly empty, so it scores near zero. That also shows when Otsu
fails: with a unimodal histogram (no real foreground/background
split) or extremely unbalanced classes, there is no valley to find
and the "best" threshold is essentially arbitrary. Otsu assumes the
image really contains two intensity populations; when it does, one
pass over the histogram replaces threshold guessing entirely.
