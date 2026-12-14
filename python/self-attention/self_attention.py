"""Scaled dot-product self-attention in pure Python (no dependencies).

Implements the core operation from the Transformer architecture:

    Attention(Q, K, V) = softmax(Q K^T / sqrt(d_k)) V

Each token produces a query, a key, and a value vector. A token's output
is a weighted average of all value vectors, where the weights come from
how well its query matches every key. An optional causal mask prevents a
token from attending to later tokens, as in decoder self-attention.
"""

from __future__ import annotations

import math

Vector = list[float]
Matrix = list[Vector]


def _validate_matrix(name: str, matrix: Matrix) -> tuple[int, int]:
    if not matrix:
        raise ValueError(f"{name} must contain at least one row")
    width = len(matrix[0])
    if width == 0:
        raise ValueError(f"{name} rows must not be empty")
    if any(len(row) != width for row in matrix):
        raise ValueError(f"{name} rows must all have the same length")
    return len(matrix), width


def softmax(scores: Vector) -> Vector:
    """Numerically stable softmax: subtract the max before exp()."""
    if not scores:
        raise ValueError("softmax needs at least one score")
    peak = max(scores)
    exps = [math.exp(score - peak) for score in scores]
    total = sum(exps)
    return [value / total for value in exps]


def attention_weights(
    queries: Matrix, keys: Matrix, causal: bool = False
) -> Matrix:
    """Return the (n_queries x n_keys) matrix of attention weights."""
    _, d_k = _validate_matrix("queries", queries)
    _, key_width = _validate_matrix("keys", keys)
    if d_k != key_width:
        raise ValueError(
            f"queries and keys must share dimension d_k, got {d_k} and {key_width}"
        )

    scale = math.sqrt(d_k)
    weights: Matrix = []
    for i, query in enumerate(queries):
        scores = [
            sum(q * k for q, k in zip(query, key)) / scale for key in keys
        ]
        if causal:
            # Future positions get -inf so softmax gives them weight 0.
            scores = [
                score if j <= i else float("-inf")
                for j, score in enumerate(scores)
            ]
        weights.append(softmax(scores))
    return weights


def scaled_dot_product_attention(
    queries: Matrix, keys: Matrix, values: Matrix, causal: bool = False
) -> tuple[Matrix, Matrix]:
    """Return (output, weights); output[i] is a weighted mix of values."""
    n_keys, _ = _validate_matrix("keys", keys)
    n_values, d_v = _validate_matrix("values", values)
    if n_keys != n_values:
        raise ValueError(
            f"keys and values must have the same number of rows, "
            f"got {n_keys} and {n_values}"
        )

    weights = attention_weights(queries, keys, causal=causal)
    output: Matrix = []
    for row in weights:
        output.append(
            [
                sum(row[j] * values[j][d] for j in range(n_values))
                for d in range(d_v)
            ]
        )
    return output, weights


def _demo() -> None:
    # Toy embeddings: each token is a 2-D vector. "cat" and "dog" point in
    # a similar direction (both animals), "sleeps" points elsewhere, so
    # attention should link the two animal tokens more strongly.
    tokens = ["cat", "dog", "sleeps"]
    embeddings: Matrix = [
        [1.0, 0.1],
        [0.9, 0.2],
        [0.1, 1.0],
    ]
    # Self-attention with Q = K = V = embeddings (identity projections).
    output, weights = scaled_dot_product_attention(
        embeddings, embeddings, embeddings
    )

    print("Attention weights (rows attend to columns):")
    print("        " + "".join(f"{token:>8}" for token in tokens))
    for token, row in zip(tokens, weights):
        print(f"{token:>8}" + "".join(f"{weight:8.3f}" for weight in row))
    print("\nOutput vectors:")
    for token, vector in zip(tokens, output):
        print(f"{token:>8}  [{vector[0]:.3f}, {vector[1]:.3f}]")


if __name__ == "__main__":
    _demo()
