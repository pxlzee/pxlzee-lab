# Levenshtein Distance & Fuzzy Matching (Monday Python)

Date: 2026-12-28

## Goal

Understand how fuzzy string matching works under the hood — the kind
of matching used to map noisy text (typos, OCR output) onto a known
list of names — by implementing Levenshtein edit distance from
scratch in pure Python, with no libraries.

## What I did

- `levenshtein.py` implements:
  - `levenshtein(a, b)` — minimum insertions, deletions, or
    substitutions to turn one string into the other. The classic
    dynamic-programming table only needs the previous row, so this
    keeps two rows: O(len(a) * len(b)) time, O(len(b)) memory.
  - `similarity(a, b)` — the distance normalised to a 0.0-1.0 score.
  - `best_matches(query, candidates, threshold, limit)` — ranks
    candidates case-insensitively, ignoring extra whitespace, and
    drops anything below the similarity threshold.
- `test_levenshtein.py` covers identical/empty strings, each single
  edit operation, classic examples (`kitten` -> `sitting` = 3),
  symmetry, similarity edge cases, ranking, threshold filtering,
  the result limit, and argument validation.

## How to run

```bash
python3 levenshtein.py
python3 -m unittest -v
```

## Result

All 18 unit tests pass. The demo matches mistyped Indonesian dish
names against a small menu:

```text
query: 'sate ayan'
  sate ayam      similarity 0.889 (distance 1)
  soto ayam      similarity 0.667 (distance 3)
query: 'nasi gorneg'
  nasi goreng    similarity 0.818 (distance 2)
query: 'bakso sapii'
  bakso sapi     similarity 0.909 (distance 1)
query: 'rendang'
```

The last query is the interesting failure: `rendang` against
`rendang sapi` scores only 7/12 = 0.583, below the default 0.6
threshold, so nothing is returned even though a human sees an
obvious match.

## What I learned

- A transposed pair (`goreng` -> `gorneg`) costs 2, not 1: plain
  Levenshtein has no transposition operation. That is exactly what
  the Damerau variant adds, and typos are full of transpositions.
- Normalised similarity punishes length differences, so a correct
  prefix of a longer candidate can fall below a threshold that
  works fine for full-length typos. Real fuzzy search usually
  combines edit distance with prefix/substring checks, or compares
  token by token, instead of relying on one score.
- The two-row DP trick is easy to get right once you see each cell
  only depends on the cell above, the cell to the left, and the
  diagonal.

## Next step

Add Damerau transposition support and a token-based score, then
check whether `rendang` and transposed typos rank correctly without
lowering the threshold for everything else.
