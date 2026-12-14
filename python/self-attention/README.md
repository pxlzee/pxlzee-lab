# Self-Attention from Scratch (Monday Python)

Date: 2026-12-14

## Goal

After studying the Transformer architecture today, I wanted to check that
I actually understood its core operation — scaled dot-product attention —
by implementing it in pure Python with no libraries:

```text
Attention(Q, K, V) = softmax(Q K^T / sqrt(d_k)) V
```

## What I did

- `self_attention.py` implements `softmax`, `attention_weights`, and
  `scaled_dot_product_attention` using plain lists of floats.
- The softmax subtracts the maximum score before `exp()` so large scores
  cannot overflow.
- An optional `causal=True` mask blocks attention to future tokens, the
  way decoder self-attention works during text generation.
- `test_self_attention.py` covers weight rows summing to 1, similar
  tokens attending to each other more, output shape, the single-token
  case, causal masking, the `sqrt(d_k)` scaling factor, dimension
  validation, and softmax overflow safety.

## How to run

```bash
python3 self_attention.py
python3 -m unittest -v
```

## Result

All 10 unit tests pass. The demo uses toy 2-D embeddings where `cat` and
`dog` point in a similar direction and `sleeps` points elsewhere, with
Q = K = V = embeddings (identity projections):

```text
Attention weights (rows attend to columns):
             cat     dog  sleeps
     cat   0.400   0.375   0.225
     dog   0.386   0.367   0.247
  sleeps   0.260   0.278   0.462

Output vectors:
     cat  [0.760, 0.340]
     dog  [0.741, 0.359]
  sleeps  [0.557, 0.543]
```

As expected, `cat` attends to `dog` (0.375) more than to `sleeps`
(0.225), and each output vector is a blend pulled toward the tokens it
attended to.

## What I learned

Writing it by hand made the three roles concrete: queries ask "what am I
looking for?", keys advertise "what do I contain?", and values are what
actually gets mixed into the output. The `sqrt(d_k)` scaling matters
because dot products grow with dimension; without it, softmax saturates
toward a single token and gradients vanish. The causal mask is also
simpler than it sounds — it is just `-inf` added to future scores before
softmax, which forces those weights to exactly zero.

## Next step

Add learned projection matrices (W_Q, W_K, W_V) and multi-head attention,
then compare the output against a tiny PyTorch implementation.
