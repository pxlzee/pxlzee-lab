"""TF-IDF from scratch — no third-party libraries.

Implements the same weighting scikit-learn's TfidfVectorizer uses by
default (smoothed idf, L2-normalised rows) plus cosine similarity, so
the numbers stop being a black box:

    idf(term) = ln((1 + n_documents) / (1 + df(term))) + 1
    tfidf     = tf * idf, then each row is scaled to unit length

A term that appears in every document gets idf 1.0 (the minimum), while
a term unique to one document gets the highest idf — common words carry
little information, rare words carry a lot.
"""

import math
import re
from collections import Counter

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text, stop_words=None):
    """Lowercase word tokens; punctuation is dropped, digits are kept.

    Stop words (an iterable of lowercase words) are removed when given.
    """
    tokens = _TOKEN_RE.findall(text.lower())
    if stop_words:
        blocked = set(stop_words)
        tokens = [token for token in tokens if token not in blocked]
    return tokens


class TfidfVectorizer:
    """Fit a vocabulary on documents and turn text into TF-IDF vectors.

    Vectors are dense lists aligned with ``vocabulary_`` (sorted, so the
    order is deterministic). Unknown words at transform time are ignored,
    which means a document with no known words becomes a zero vector.
    """

    def __init__(self, stop_words=None, sublinear_tf=False, smooth_idf=True):
        self.stop_words = stop_words
        self.sublinear_tf = sublinear_tf
        self.smooth_idf = smooth_idf
        self.vocabulary_ = []
        self.idf_ = []
        self._index = {}

    def fit(self, documents):
        documents = list(documents)
        if not documents:
            raise ValueError("at least one document is required")
        doc_freq = Counter()
        for document in documents:
            for term in set(tokenize(document, self.stop_words)):
                doc_freq[term] += 1
        if not doc_freq:
            raise ValueError("empty vocabulary: documents produced no tokens")
        self.vocabulary_ = sorted(doc_freq)
        self._index = {term: i for i, term in enumerate(self.vocabulary_)}
        n = len(documents)
        self.idf_ = [self._idf(n, doc_freq[term]) for term in self.vocabulary_]
        return self

    def _idf(self, n_documents, df):
        if self.smooth_idf:
            return math.log((1 + n_documents) / (1 + df)) + 1.0
        return math.log(n_documents / df) + 1.0

    def transform(self, documents):
        if not self.vocabulary_:
            raise ValueError("vectorizer is not fitted yet; call fit first")
        return [self._vectorize(document) for document in documents]

    def fit_transform(self, documents):
        documents = list(documents)
        return self.fit(documents).transform(documents)

    def _vectorize(self, document):
        counts = Counter(
            token
            for token in tokenize(document, self.stop_words)
            if token in self._index
        )
        vector = [0.0] * len(self.vocabulary_)
        for term, count in counts.items():
            tf = 1.0 + math.log(count) if self.sublinear_tf else float(count)
            vector[self._index[term]] = tf * self.idf_[self._index[term]]
        norm = math.sqrt(sum(value * value for value in vector))
        if norm:
            vector = [value / norm for value in vector]
        return vector


def cosine_similarity(a, b):
    """Cosine of the angle between two vectors; 0.0 if either is zero."""
    if len(a) != len(b):
        raise ValueError("vectors must have the same length")
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if not norm_a or not norm_b:
        return 0.0
    return dot / (norm_a * norm_b)


def rank_documents(vectorizer, document_vectors, query, top_k=None):
    """Rank fitted documents against a free-text query.

    Returns [(index, score), ...] sorted by descending cosine similarity;
    ties keep the original document order.
    """
    query_vector = vectorizer.transform([query])[0]
    scored = [
        (index, cosine_similarity(query_vector, vector))
        for index, vector in enumerate(document_vectors)
    ]
    scored.sort(key=lambda item: -item[1])
    return scored[:top_k] if top_k is not None else scored


if __name__ == "__main__":
    # Synthetic example: four short notes, then search them.
    documents = [
        "rendang sapi dimasak santan dan rempah sampai empuk",
        "sate ayam dibakar lalu disiram bumbu kacang pedas",
        "nasi goreng dimasak dengan kecap telur dan ayam suwir",
        "kopi tubruk diseduh air panas tanpa gula",
    ]
    vectorizer = TfidfVectorizer(stop_words={"dan", "dengan", "lalu", "tanpa"})
    vectors = vectorizer.fit_transform(documents)
    print(f"vocabulary: {len(vectorizer.vocabulary_)} terms")
    rarest = max(zip(vectorizer.idf_, vectorizer.vocabulary_))
    commonest = min(zip(vectorizer.idf_, vectorizer.vocabulary_))
    print(f"highest idf: {rarest[1]!r} ({rarest[0]:.3f})")
    print(f"lowest idf:  {commonest[1]!r} ({commonest[0]:.3f})")
    for query in ("ayam bumbu kacang", "kopi panas", "pizza keju"):
        print(f"\nquery: {query!r}")
        for index, score in rank_documents(vectorizer, vectors, query, top_k=2):
            print(f"  {score:.3f}  {documents[index]}")
