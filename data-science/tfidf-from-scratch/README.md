# TF-IDF from scratch

Wednesday data-science entry, 2026-12-30.

## Goal

TF-IDF is the weighting I reach for before any text classifier, but I
had only ever called it through scikit-learn. This is a small
pure-Python implementation (standard library only, Python 3.9+) that
follows the same defaults scikit-learn uses — smoothed idf and
L2-normalised rows — so the numbers stop being a black box.

## How it works

- `tfidf.py` — `tokenize()` lowercases, keeps `[a-z0-9]+` tokens, drops
  punctuation, and removes optional stop words.
  `TfidfVectorizer` builds a sorted vocabulary in `fit()`, computes
  `idf(term) = ln((1 + n_documents) / (1 + df(term))) + 1`, and
  `transform()` returns dense vectors aligned with `vocabulary_`, each
  scaled to unit length. Options: `stop_words`, `sublinear_tf`
  (`1 + ln(tf)` instead of raw counts), and `smooth_idf`.
- Unknown words at transform time are ignored, so a document with no
  known words becomes a zero vector instead of crashing.
- `cosine_similarity()` returns 0.0 when either vector is zero, and
  `rank_documents()` scores fitted documents against a free-text query
  — a tiny search engine in a few lines.
- The demo in `__main__` fits four synthetic Indonesian food notes and
  searches them. All data here is made up for the example.

## Run it

No installation needed — standard library only.

```sh
python3 tfidf.py                        # demo: fit + search
python3 -m unittest test_tfidf -v       # 18 tests
```

## Result

18 tests pass. They cover the tokenizer (lowercasing, punctuation,
digits, stop words), idf against a hand calculation, a term in every
document scoring idf 1.0, L2 normalisation, sublinear tf dampening
repetition, unknown words producing a zero vector, cosine similarity,
search ranking, and error cases (empty fit, transform before fit).

Demo output: the four notes produce a 25-term vocabulary. The rarest
terms (e.g. `tubruk`) get idf 1.916 while `ayam`, which appears in two
documents, gets the lowest idf at 1.511. Searching `ayam bumbu kacang`
ranks the sate note first with cosine similarity 0.629, ahead of the
nasi goreng note at 0.154; `kopi panas` finds the kopi tubruk note at
0.577; and `pizza keju` — words the corpus never saw — scores 0.000
against everything, exactly as a zero vector should.

## Lesson

Two choices do most of the work. Idf is what makes rare words count:
a word in every document carries no signal (idf 1.0, the floor), while
a word unique to one document is the strongest clue it has. And
L2 normalisation is what makes documents comparable at all — without
it, a long document wins every search just by repeating words. The
smoothing (`+1` in numerator and denominator) quietly prevents both
division by zero and negative weights, which is why scikit-learn
defaults to it.
