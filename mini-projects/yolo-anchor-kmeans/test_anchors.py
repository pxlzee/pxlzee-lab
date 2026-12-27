"""Tests for anchors.py — run with: python3 test_anchors.py"""

import random

from anchors import avg_iou, format_anchors, iou_wh, kmeans_anchors, parse_label_sizes

passed = 0


def check(name, condition):
    global passed
    assert condition, f"FAILED: {name}"
    passed += 1
    print(f"ok - {name}")


def check_raises(name, fn):
    try:
        fn()
    except ValueError:
        check(name, True)
    else:
        check(name, False)


def close(a, b, tol=1e-9):
    return abs(a - b) <= tol


# --- iou_wh ---------------------------------------------------------------
check("identical shapes have IoU 1", close(iou_wh((0.2, 0.3), (0.2, 0.3)), 1.0))
check("half-size square inside has IoU 0.25", close(iou_wh((0.1, 0.1), (0.2, 0.2)), 0.25))
check("IoU is symmetric", close(iou_wh((0.4, 0.1), (0.1, 0.4)), iou_wh((0.1, 0.4), (0.4, 0.1))))
# Tall-thin vs short-wide: intersection 0.1*0.1, union 0.04+0.04-0.01.
check("crossed shapes IoU", close(iou_wh((0.4, 0.1), (0.1, 0.4)), 0.01 / 0.07))

# --- parse_label_sizes ------------------------------------------------------
sizes = parse_label_sizes(["0 0.5 0.5 0.2 0.3", "", "  ", "2 0.1 0.9 0.05 0.05"])
check("parses sizes and skips blank lines", sizes == [(0.2, 0.3), (0.05, 0.05)])
check_raises("rejects wrong field count", lambda: parse_label_sizes(["0 0.5 0.5 0.2"]))
check_raises("rejects non-numeric line", lambda: parse_label_sizes(["a b c d e"]))
check_raises("rejects centre outside 0-1", lambda: parse_label_sizes(["0 1.5 0.5 0.2 0.2"]))
check_raises("rejects zero width", lambda: parse_label_sizes(["0 0.5 0.5 0 0.2"]))
check_raises("rejects width above 1", lambda: parse_label_sizes(["0 0.5 0.5 1.2 0.2"]))

# --- kmeans_anchors ---------------------------------------------------------
check("k=1 anchor is the mean size",
      kmeans_anchors([(0.1, 0.2), (0.3, 0.4)], 1) == [(0.2, 0.30000000000000004)])

small = [(0.05, 0.05)] * 10
wide = [(0.40, 0.15)] * 10
tall = [(0.10, 0.45)] * 10
boxes = small + wide + tall
anchors = kmeans_anchors(boxes, 3)
check("three distinct shapes recovered",
      all(close(a[0], b[0], 1e-9) and close(a[1], b[1], 1e-9)
          for a, b in zip(anchors, [(0.05, 0.05), (0.10, 0.45), (0.40, 0.15)])))
check("anchors sorted by area ascending",
      [w * h for w, h in anchors] == sorted(w * h for w, h in anchors))
check("perfect fit gives avg IoU 1", close(avg_iou(boxes, anchors), 1.0))

rng = random.Random(7)
noisy = []
for cw, ch in ((0.05, 0.05), (0.35, 0.15), (0.10, 0.40)):
    for _ in range(30):
        noisy.append((max(0.01, rng.gauss(cw, 0.015)), max(0.01, rng.gauss(ch, 0.015))))
check("more anchors fit noisy data better",
      avg_iou(noisy, kmeans_anchors(noisy, 3)) > avg_iou(noisy, kmeans_anchors(noisy, 1)) + 0.2)
check("same seed gives same anchors",
      kmeans_anchors(noisy, 4, seed=1) == kmeans_anchors(noisy, 4, seed=1))
check("k equals box count still works", len(kmeans_anchors(boxes[:5], 5)) == 5)
check_raises("rejects empty boxes", lambda: kmeans_anchors([], 1))
check_raises("rejects k=0", lambda: kmeans_anchors(boxes, 0))
check_raises("rejects k larger than box count", lambda: kmeans_anchors(boxes[:2], 3))
check_raises("rejects invalid box size", lambda: kmeans_anchors([(0.0, 0.5)], 1))
check_raises("avg_iou rejects empty anchors", lambda: avg_iou(boxes, []))

# --- format_anchors ---------------------------------------------------------
check("formats pixel pairs for a 640 image",
      format_anchors([(0.05, 0.05), (0.5, 0.25)]) == "32,32, 320,160")
check("respects a custom image size",
      format_anchors([(0.5, 0.5)], image_size=416) == "208,208")

print(f"\n{passed}/{passed} tests passed")
