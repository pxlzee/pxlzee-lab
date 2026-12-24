"""Intersection over Union (IoU) and Non-Maximum Suppression (NMS)
from scratch, in pure Python with no libraries.

Object detectors such as YOLO do not output one box per object. They
output many overlapping candidate boxes, each with a class label and a
confidence score, and a post-processing step has to collapse those
candidates down to one box per object. That step is NMS, and the
overlap measure it relies on is IoU. Both are usually hidden inside
the framework, so this module implements them explicitly.

Boxes use corner coordinates: (x_min, y_min) is the top-left corner
and (x_max, y_max) is the bottom-right corner.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Detection:
    """One candidate detection: a box, a class label, and a score."""

    x_min: float
    y_min: float
    x_max: float
    y_max: float
    label: str = "object"
    score: float = 1.0

    def __post_init__(self):
        if self.x_max <= self.x_min or self.y_max <= self.y_min:
            raise ValueError(
                "box must have positive width and height, got "
                f"({self.x_min}, {self.y_min}) to ({self.x_max}, {self.y_max})"
            )
        if not 0.0 <= self.score <= 1.0:
            raise ValueError(f"score must be in 0..1, got {self.score}")

    @property
    def area(self):
        return (self.x_max - self.x_min) * (self.y_max - self.y_min)


def intersection_area(a, b):
    """Area of overlap between two boxes; 0 when they only touch."""
    width = min(a.x_max, b.x_max) - max(a.x_min, b.x_min)
    height = min(a.y_max, b.y_max) - max(a.y_min, b.y_min)
    if width <= 0 or height <= 0:
        return 0.0
    return width * height


def iou(a, b):
    """Intersection over Union of two boxes, in 0..1.

    1.0 means the boxes are identical, 0.0 means they do not overlap.
    The union is area(a) + area(b) - intersection, so the shared part
    is not counted twice.
    """
    intersection = intersection_area(a, b)
    union = a.area + b.area - intersection
    return intersection / union


def non_max_suppression(detections, iou_threshold=0.5, class_aware=True):
    """Keep the highest-scoring box and suppress its near-duplicates.

    Greedy algorithm: sort candidates by score descending, repeatedly
    take the best remaining box into the result, and discard every
    other box whose IoU with it is strictly greater than
    ``iou_threshold``.

    With ``class_aware=True`` (the default, and what YOLO-style
    detectors do) a box only suppresses boxes with the same label, so
    two different objects that happen to overlap both survive. With
    ``class_aware=False`` any overlapping box is suppressed regardless
    of label.

    Returns the kept detections in descending score order. Ties keep
    their original input order, so the result is deterministic.
    """
    if not 0.0 <= iou_threshold <= 1.0:
        raise ValueError(f"iou_threshold must be in 0..1, got {iou_threshold}")

    # Stable sort: equal scores keep input order.
    candidates = sorted(detections, key=lambda d: d.score, reverse=True)
    kept = []
    while candidates:
        best = candidates.pop(0)
        kept.append(best)
        candidates = [
            other
            for other in candidates
            if (class_aware and other.label != best.label)
            or iou(best, other) <= iou_threshold
        ]
    return kept


def _demo():
    # Synthetic detector output for one image: three overlapping
    # guesses for the same cat, a dog standing in front of the cat
    # (overlapping it), and a second cat further away.
    detections = [
        Detection(10, 10, 110, 110, label="cat", score=0.92),
        Detection(14, 12, 112, 108, label="cat", score=0.85),  # near-duplicate
        Detection(8, 16, 104, 116, label="cat", score=0.61),   # near-duplicate
        Detection(20, 20, 120, 120, label="dog", score=0.88),  # overlaps cat
        Detection(300, 200, 380, 280, label="cat", score=0.77),  # separate cat
    ]

    print("Candidate detections:")
    for d in detections:
        print(f"  {d.label:4s} score={d.score:.2f} "
              f"box=({d.x_min}, {d.y_min})-({d.x_max}, {d.y_max})")

    print(f"\nIoU(best cat, duplicate cat) = {iou(detections[0], detections[1]):.3f}")
    print(f"IoU(best cat, overlapping dog) = {iou(detections[0], detections[3]):.3f}")

    for class_aware in (True, False):
        kept = non_max_suppression(detections, iou_threshold=0.5,
                                   class_aware=class_aware)
        mode = "class-aware" if class_aware else "class-agnostic"
        print(f"\nAfter {mode} NMS (IoU threshold 0.5): {len(kept)} kept")
        for d in kept:
            print(f"  {d.label:4s} score={d.score:.2f} "
                  f"box=({d.x_min}, {d.y_min})-({d.x_max}, {d.y_max})")


if __name__ == "__main__":
    _demo()
