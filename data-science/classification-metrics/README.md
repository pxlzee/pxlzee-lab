# Classification metrics from scratch

Wednesday data-science entry, 2026-12-23.

## Goal

I spent today comparing two text classifiers and quoting accuracy,
precision, recall, and F1 from a library report. I wanted to be able to
derive every one of those numbers myself, so this is a small pure-Python
module (no third-party libraries) that builds the confusion matrix and
computes the scores from it.

## How it works

- `metrics.py` — `confusion_matrix()` returns `(labels, matrix)` with
  rows = true label, columns = predicted label; labels are the sorted
  union of both sequences unless an explicit order is given, so a class
  that only appears in predictions still gets a row and column.
  `per_class_scores()` reads TP off the diagonal, FP from the rest of
  the column, FN from the rest of the row, then
  precision = TP/(TP+FP), recall = TP/(TP+FN), F1 = harmonic mean.
  `macro_average()` is the unweighted mean across classes.
  `format_report()` prints the matrix and a per-class table.
- Zero division follows scikit-learn's `zero_division=0`: a class that
  is never predicted scores precision 0.0 instead of crashing.
- The demo in `__main__` scores two synthetic models on the same 12
  labelled items (positive / negative / neutral). All data here is
  made up for the example.

## Run it

```sh
python3 metrics.py                      # demo report for two models
python3 -m unittest -v test_metrics     # 12 tests
```

## Result

12 tests pass. They cover the matrix layout (including a label that
only appears in predictions and an explicit label order), hand-computed
precision/recall/F1 and macro averages for a 4-sample case, perfect
predictions scoring 1.0, a never-predicted class scoring 0.0, and
input validation (length mismatch, empty input, unknown label).

Demo output: model A reaches accuracy 0.750 with macro F1 0.750, model B
accuracy 0.667 with macro F1 0.675 — and B's per-class table shows why:
its "neutral" precision is a perfect 1.000 while "positive" recall is
only 0.500, a weakness the single accuracy number hides.

## Lesson

Accuracy alone can flatter a model. The confusion matrix shows *where*
the mistakes go (which class absorbs them), and macro-averaged F1
punishes a model that ignores a rare class even when overall accuracy
looks fine. Writing the formulas once by hand made the library report
much easier to read afterwards.
