"""Classification metrics from scratch — no third-party libraries.

Implements the confusion matrix plus accuracy, per-class precision /
recall / F1, and macro-averaged scores, the same numbers scikit-learn
reports, so the formulas stop being a black box.
"""


def _check(y_true, y_pred):
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must have the same length")
    if not y_true:
        raise ValueError("at least one sample is required")


def labels_of(y_true, y_pred):
    """Sorted union of labels seen in either sequence."""
    return sorted(set(y_true) | set(y_pred), key=str)


def confusion_matrix(y_true, y_pred, labels=None):
    """Return (labels, matrix) where matrix[i][j] counts samples whose
    true label is labels[i] and predicted label is labels[j]."""
    _check(y_true, y_pred)
    labels = labels_of(y_true, y_pred) if labels is None else list(labels)
    index = {label: i for i, label in enumerate(labels)}
    matrix = [[0] * len(labels) for _ in labels]
    for true, pred in zip(y_true, y_pred):
        if true not in index or pred not in index:
            raise ValueError("label not present in the supplied labels list")
        matrix[index[true]][index[pred]] += 1
    return labels, matrix


def accuracy(y_true, y_pred):
    _check(y_true, y_pred)
    correct = sum(1 for true, pred in zip(y_true, y_pred) if true == pred)
    return correct / len(y_true)


def _safe_div(numerator, denominator):
    return numerator / denominator if denominator else 0.0


def per_class_scores(y_true, y_pred, labels=None):
    """Dict label -> {tp, fp, fn, support, precision, recall, f1}.

    A class that is never predicted gets precision 0.0 and a class with
    no true samples gets recall 0.0, matching scikit-learn's
    zero_division=0 behaviour instead of crashing.
    """
    labels, matrix = confusion_matrix(y_true, y_pred, labels)
    scores = {}
    for i, label in enumerate(labels):
        tp = matrix[i][i]
        fp = sum(matrix[row][i] for row in range(len(labels))) - tp
        fn = sum(matrix[i]) - tp
        precision = _safe_div(tp, tp + fp)
        recall = _safe_div(tp, tp + fn)
        f1 = _safe_div(2 * precision * recall, precision + recall)
        scores[label] = {
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "support": sum(matrix[i]),
            "precision": precision,
            "recall": recall,
            "f1": f1,
        }
    return scores


def macro_average(y_true, y_pred, labels=None):
    """Unweighted mean of per-class precision / recall / F1.

    Every class counts equally, so a rare class the model always misses
    drags the score down even when overall accuracy looks fine.
    """
    scores = per_class_scores(y_true, y_pred, labels)
    n = len(scores)
    return {
        metric: sum(s[metric] for s in scores.values()) / n
        for metric in ("precision", "recall", "f1")
    }


def format_report(y_true, y_pred, labels=None):
    labels, matrix = confusion_matrix(y_true, y_pred, labels)
    scores = per_class_scores(y_true, y_pred, labels)
    macro = macro_average(y_true, y_pred, labels)
    width = max(len(str(label)) for label in labels)
    lines = ["confusion matrix (rows = true, cols = predicted)"]
    lines.append(" " * (width + 1) + " ".join(f"{str(l):>{width}}" for l in labels))
    for label, row in zip(labels, matrix):
        lines.append(f"{str(label):>{width}} " + " ".join(f"{v:>{width}}" for v in row))
    lines.append("")
    lines.append(f"{'label':>{width}}  precision  recall     f1  support")
    for label in labels:
        s = scores[label]
        lines.append(
            f"{str(label):>{width}}  {s['precision']:9.3f}  {s['recall']:6.3f}"
            f"  {s['f1']:5.3f}  {s['support']:7d}"
        )
    lines.append(
        f"{'macro':>{width}}  {macro['precision']:9.3f}  {macro['recall']:6.3f}"
        f"  {macro['f1']:5.3f}  {len(y_true):7d}"
    )
    lines.append(f"accuracy: {accuracy(y_true, y_pred):.3f} on {len(y_true)} samples")
    return "\n".join(lines)


if __name__ == "__main__":
    # Synthetic example: two text classifiers scored on the same 12 items.
    y_true = ["pos", "pos", "pos", "pos", "neg", "neg",
              "neg", "neg", "neu", "neu", "neu", "neu"]
    model_a = ["pos", "pos", "neg", "pos", "neg", "neg",
               "neu", "neg", "neu", "pos", "neu", "neu"]
    model_b = ["pos", "neg", "neg", "pos", "neg", "pos",
               "neg", "neg", "neu", "neu", "pos", "neu"]
    for name, pred in (("model A", model_a), ("model B", model_b)):
        print(f"== {name} ==")
        print(format_report(y_true, pred))
        print()
