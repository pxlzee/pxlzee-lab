# IoU and Non-Maximum Suppression from Scratch (Thursday Computer Vision)

Date: 2026-12-24

## Goal

Object detectors such as YOLO do not output one box per object. They
output many overlapping candidate boxes, each with a class label and a
confidence score, and something has to collapse those candidates down
to one box per object. That something is Non-Maximum Suppression
(NMS), built on the Intersection over Union (IoU) overlap measure.
Both normally hide inside the framework, so I implemented them in
pure Python with no libraries to see the actual arithmetic.

IoU of two boxes is `intersection / union`, where the union is
`area(a) + area(b) - intersection` so the shared part is not counted
twice. It ranges from 0 (no overlap) to 1 (identical boxes).

NMS is greedy: sort candidates by score descending, take the best
remaining box, discard every other box whose IoU with it is above a
threshold (default 0.5), and repeat.

## What I did

- `nms.py` implements a validated `Detection` dataclass (corner
  coordinates, label, score in 0..1), `intersection_area`, `iou`, and
  `non_max_suppression` with an optional class-aware mode.
- Class-aware NMS (the default, as in YOLO-style detectors) only lets
  a box suppress boxes with the same label, so two different objects
  that overlap both survive. Class-agnostic mode suppresses any
  overlapping box regardless of label.
- `test_nms.py` covers identical/disjoint/edge-touching boxes, a
  hand-computed partial overlap (IoU = 1/3), a contained box
  (IoU = area ratio), symmetry, duplicate suppression, the exact
  threshold boundary, class-aware vs class-agnostic behaviour,
  score ordering, tie handling, and the validation errors.

## How to run

```bash
python3 nms.py
python3 -m unittest -v
```

## Result

All 16 unit tests pass. The demo feeds five synthetic detections —
three overlapping guesses for one cat, a dog overlapping that cat,
and a second cat elsewhere — through NMS:

```text
Candidate detections:
  cat  score=0.92 box=(10, 10)-(110, 110)
  cat  score=0.85 box=(14, 12)-(112, 108)
  cat  score=0.61 box=(8, 16)-(104, 116)
  dog  score=0.88 box=(20, 20)-(120, 120)
  cat  score=0.77 box=(300, 200)-(380, 280)

IoU(best cat, duplicate cat) = 0.904
IoU(best cat, overlapping dog) = 0.681

After class-aware NMS (IoU threshold 0.5): 3 kept
  cat  score=0.92 box=(10, 10)-(110, 110)
  dog  score=0.88 box=(20, 20)-(120, 120)
  cat  score=0.77 box=(300, 200)-(380, 280)

After class-agnostic NMS (IoU threshold 0.5): 2 kept
  cat  score=0.92 box=(10, 10)-(110, 110)
  cat  score=0.77 box=(300, 200)-(380, 280)
```

The duplicate cat boxes (IoU 0.904 with the winner) are suppressed,
the separate cat survives, and the dog survives only in class-aware
mode — class-agnostic NMS wrongly deletes it because it overlaps the
cat at IoU 0.681.

## What I learned

- IoU punishes size mismatch as well as position mismatch. A small
  box fully inside a big one has IoU equal to the area ratio (0.04
  in the tests), even though it is "completely correct" positionally.
  That is why IoU thresholds in evaluation (mAP@0.5) are stricter
  than they look.
- Boxes that only touch at an edge have zero overlap, not a sliver:
  the intersection width/height goes to exactly 0. Off-by-one
  conventions (inclusive vs exclusive coordinates) are where
  hand-rolled IoU usually goes wrong.
- The threshold comparison being strict (`>` not `>=`) matters at
  the boundary: a box at exactly the threshold IoU is kept. Small
  detail, but it decides borderline detections.
- Class-aware vs class-agnostic is a real modelling choice, not a
  detail. In a crowded scene, class-agnostic NMS deletes genuinely
  different overlapping objects; class-aware keeps them but can
  leave duplicate boxes of different labels on the same object.

## Next step

Try soft-NMS, which decays the scores of overlapping boxes instead
of deleting them outright, and compare what survives on the same
synthetic detections.
