# Sobel Edge Detection from Scratch (Thursday Computer Vision)

Date: 2026-12-17

## Goal

Edge detection is the first step in a lot of computer-vision pipelines,
and libraries hide it behind one function call. I wanted to see the
actual arithmetic, so I implemented the Sobel operator in pure Python
with no libraries: a grayscale image is just a list of rows of ints in
0..255.

The Sobel operator estimates the image gradient by convolving the
image with two 3x3 kernels:

```text
Gx (vertical edges)        Gy (horizontal edges)
-1  0  +1                  -1  -2  -1
-2  0  +2                   0   0   0
-1  0  +1                  +1  +2  +1
```

Edge strength at each pixel is `sqrt(Gx^2 + Gy^2)`; pixels at or above
a threshold (default 200) become white in a binary edge map.
Out-of-image neighbours count as 0 (zero padding).

## What I did

- `sobel.py` implements `convolve` (3x3 kernel, zero padding),
  `gradient_magnitude`, `edge_map`, and an ASCII renderer so the
  result is visible in a terminal without any image files.
- Input validation rejects empty or ragged images and pixels outside
  0..255, so malformed data fails loudly instead of silently
  producing a plausible-looking edge map.
- `test_sobel.py` covers the identity kernel, zero gradient on a
  uniform image, a vertical edge responding only on Gx (peak
  4 * 255 = 1020), a horizontal edge responding only on Gy, sign
  flipping when the edge direction reverses, the square outline
  being detected while flat interior/background is not, threshold
  behaviour, and the validation errors.

## How to run

```bash
python3 sobel.py
python3 -m unittest -v
```

## Result

All 13 unit tests pass. The demo runs Sobel on a synthetic bright
square on a dark background:

```text
Input (bright square on dark background):
............
............
............
...######...
...######...
...######...
...######...
...######...
...######...
............
............
............

Sobel edge map (threshold 200):
............
............
..########..
..########..
..##....##..
..##....##..
..##....##..
..##....##..
..########..
..########..
............
............

Peak gradient magnitude: 1081.9
Edge pixels: 48 of 144
```

The outline is found correctly, and the flat interior and background
stay empty.

## What I learned

- The detected outline is **two pixels thick**, not one. Pixels on
  both sides of the boundary have the step inside their 3x3 window,
  so both respond strongly. That is why real pipelines add
  non-maximum suppression (as in Canny) to thin edges to one pixel.
- The peak magnitude is 1081.9, higher than the 1020 of a straight
  black-to-white step, because at the square's corners both Gx and
  Gy fire at once and the magnitude combines them. Corners are where
  gradient-based detectors respond most — the same reason corner
  detectors look for strong responses in *both* directions.
- The middle row/column of each Sobel kernel is weighted 2, which
  smooths slightly along the edge direction while differentiating
  across it. Sobel is a derivative and a small blur in one kernel,
  which is why it is less noise-sensitive than a plain
  `[-1, 0, 1]` difference.

## Next step

Add Gaussian blur before Sobel and compare edge maps on a noisy
version of the square, then try non-maximum suppression to thin the
outline to one pixel.
