"""Levenshtein distance and fuzzy string matching, pure Python.

The edit distance between two strings is the minimum number of
single-character insertions, deletions, or substitutions needed to
turn one into the other. It is the classic way to match noisy text
(typos, OCR output) against a known list of candidates.

The dynamic-programming table only ever needs the previous row, so
this implementation keeps two rows instead of the full matrix:
O(len(a) * len(b)) time, O(len(b)) memory.
"""


def levenshtein(a, b):
    """Return the edit distance between strings ``a`` and ``b``."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    # Keep b the shorter string so the rows stay small.
    if len(b) > len(a):
        a, b = b, a

    previous = list(range(len(b) + 1))
    for i, char_a in enumerate(a, start=1):
        current = [i]
        for j, char_b in enumerate(b, start=1):
            substitution = previous[j - 1] + (0 if char_a == char_b else 1)
            current.append(min(
                previous[j] + 1,      # delete char_a
                current[j - 1] + 1,   # insert char_b
                substitution,         # keep or substitute
            ))
        previous = current
    return previous[-1]


def similarity(a, b):
    """Return a 0.0-1.0 similarity: 1.0 means identical strings."""
    longest = max(len(a), len(b))
    if longest == 0:
        return 1.0
    return 1.0 - levenshtein(a, b) / longest


def _normalise(text):
    return " ".join(text.strip().lower().split())


def best_matches(query, candidates, threshold=0.6, limit=3):
    """Rank ``candidates`` by similarity to ``query``.

    Matching is case-insensitive and ignores extra whitespace.
    Returns a list of ``(candidate, score)`` pairs with
    ``score >= threshold``, best first; ties keep the original
    candidate order. At most ``limit`` pairs are returned.
    """
    if not 0.0 <= threshold <= 1.0:
        raise ValueError("threshold must be between 0.0 and 1.0")
    if limit < 1:
        raise ValueError("limit must be at least 1")

    normalised_query = _normalise(query)
    scored = []
    for index, candidate in enumerate(candidates):
        score = similarity(normalised_query, _normalise(candidate))
        if score >= threshold:
            scored.append((-score, index, candidate, score))
    scored.sort()
    return [(candidate, score) for _, _, candidate, score in scored[:limit]]


if __name__ == "__main__":
    menu = [
        "nasi goreng", "mie goreng", "sate ayam", "soto ayam",
        "rendang sapi", "gado gado", "bakso sapi", "ayam geprek",
    ]
    for typo in ["sate ayan", "nasi gorneg", "bakso sapii", "rendang"]:
        print(f"query: {typo!r}")
        for name, score in best_matches(typo, menu):
            print(f"  {name:<14} similarity {score:.3f} "
                  f"(distance {levenshtein(typo, name)})")
