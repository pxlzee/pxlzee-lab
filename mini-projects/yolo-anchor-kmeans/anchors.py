"""K-means anchor boxes for YOLO-style detectors, pure Python.

Anchor-based detectors (YOLOv2-v5 style) do not predict box sizes from
scratch: each grid cell refines a small set of prior shapes called
anchors. Anchors that match the dataset's real box shapes make training
easier, so they are usually fitted to the labels with k-means.

The twist compared to textbook k-means: distance is ``1 - IoU`` between
width/height pairs (boxes compared as if sharing a centre), not Euclidean
distance. A tall-thin box and a short-wide box can have similar Euclidean
distance to a square anchor while overlapping it very differently.

Sizes here are normalised (0-1), exactly as stored in YOLO label files:
``<class> <cx> <cy> <w> <h>``. Only ``w`` and ``h`` matter for anchors.
"""

from __future__ import annotations

import random
from collections.abc import Iterable, Sequence

Box = tuple[float, float]  # (width, height), normalised 0-1


def parse_label_sizes(lines: Iterable[str]) -> list[Box]:
    """Extract (w, h) from YOLO label lines, skipping blank lines."""
    sizes: list[Box] = []
    for line in lines:
        parts = line.split()
        if not parts:
            continue
        if len(parts) != 5:
            raise ValueError(f"label line must have 5 fields: {line!r}")
        try:
            _cls, cx, cy, w, h = (float(p) for p in parts)
        except ValueError:
            raise ValueError(f"label line is not numeric: {line!r}") from None
        if not (0.0 <= cx <= 1.0 and 0.0 <= cy <= 1.0):
            raise ValueError(f"centre outside 0-1: {line!r}")
        _check_size((w, h))
        sizes.append((w, h))
    return sizes


def _check_size(box: Box) -> None:
    w, h = box
    if not (0.0 < w <= 1.0 and 0.0 < h <= 1.0):
        raise ValueError(f"box size must be in (0, 1], got {box!r}")


def iou_wh(a: Box, b: Box) -> float:
    """IoU of two (w, h) shapes aligned at the same centre."""
    inter = min(a[0], b[0]) * min(a[1], b[1])
    union = a[0] * a[1] + b[0] * b[1] - inter
    return inter / union


def avg_iou(boxes: Sequence[Box], anchors: Sequence[Box]) -> float:
    """Mean IoU of each box with its best-matching anchor."""
    if not boxes or not anchors:
        raise ValueError("boxes and anchors must both be non-empty")
    return sum(max(iou_wh(box, anchor) for anchor in anchors) for box in boxes) / len(boxes)


def _initial_centres(boxes: Sequence[Box], k: int, rng: random.Random) -> list[Box]:
    """k-means++ style seeding with 1-IoU distance, driven by ``rng``."""
    centres = [boxes[rng.randrange(len(boxes))]]
    while len(centres) < k:
        weights = [min(1.0 - iou_wh(box, c) for c in centres) ** 2 for box in boxes]
        total = sum(weights)
        if total == 0.0:  # every box already identical to a centre
            centres.append(boxes[rng.randrange(len(boxes))])
            continue
        pick = rng.random() * total
        running = 0.0
        for box, weight in zip(boxes, weights):
            running += weight
            if running >= pick:
                centres.append(box)
                break
    return centres


def kmeans_anchors(
    boxes: Sequence[Box],
    k: int,
    *,
    seed: int = 42,
    max_iter: int = 100,
) -> list[Box]:
    """Fit ``k`` anchor shapes to ``boxes``; result sorted by area ascending.

    Deterministic for a given seed. Empty clusters are re-seeded with the
    box that currently fits its anchor worst, so no anchor is wasted.
    """
    if not boxes:
        raise ValueError("need at least one box")
    if not 1 <= k <= len(boxes):
        raise ValueError(f"k must be between 1 and {len(boxes)}, got {k}")
    for box in boxes:
        _check_size(box)

    rng = random.Random(seed)
    centres = _initial_centres(boxes, k, rng)

    for _ in range(max_iter):
        clusters: list[list[Box]] = [[] for _ in range(k)]
        for box in boxes:
            nearest = max(range(k), key=lambda i: iou_wh(box, centres[i]))
            clusters[nearest].append(box)

        new_centres: list[Box] = []
        for i, cluster in enumerate(clusters):
            if cluster:
                new_centres.append(
                    (
                        sum(b[0] for b in cluster) / len(cluster),
                        sum(b[1] for b in cluster) / len(cluster),
                    )
                )
            else:
                worst = min(boxes, key=lambda b: max(iou_wh(b, c) for c in centres))
                new_centres.append(worst)

        if new_centres == centres:
            break
        centres = new_centres

    return sorted(centres, key=lambda c: c[0] * c[1])


def format_anchors(anchors: Sequence[Box], image_size: int = 640) -> str:
    """Render anchors as pixel pairs, the form YOLO configs expect."""
    return ", ".join(
        f"{round(w * image_size)},{round(h * image_size)}" for w, h in anchors
    )


def _demo() -> None:
    # Synthetic label sizes: small square objects, wide vehicles, tall people.
    rng = random.Random(7)
    labels = []
    for centre_w, centre_h, count in ((0.05, 0.05, 40), (0.35, 0.15, 30), (0.10, 0.40, 30)):
        for _ in range(count):
            w = min(1.0, max(0.01, rng.gauss(centre_w, 0.015)))
            h = min(1.0, max(0.01, rng.gauss(centre_h, 0.015)))
            labels.append(f"0 0.500000 0.500000 {w:.6f} {h:.6f}")

    boxes = parse_label_sizes(labels)
    for k in (1, 3, 6):
        anchors = kmeans_anchors(boxes, k)
        print(f"k={k}  avg IoU={avg_iou(boxes, anchors):.3f}  anchors(px@640)={format_anchors(anchors)}")


if __name__ == "__main__":
    _demo()
