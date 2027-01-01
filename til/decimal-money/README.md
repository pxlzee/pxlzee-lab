# TIL: money with Decimal and integer cents, not float

## Goal

Learn why money math breaks with `float` and practice the safe pattern:
store and add amounts as an integer number of cents (the smallest unit),
parse human input through `decimal.Decimal` with explicit `ROUND_HALF_UP`
rounding, and refuse `float` inputs so an inexact value can never sneak in.

Floats are binary fractions, so most decimal amounts cannot be represented
exactly. `0.1 + 0.2` is `0.30000000000000004`, and errors like that pile up
in totals, discounts, and bill splits until the books no longer balance.

## How to run

Python 3.9+, standard library only, no dependencies.

```bash
python3 money.py
python3 -m unittest test_money -v
```

## What's inside

- `to_cents(amount)` — parse a `str`/`int`/`Decimal` amount into integer
  cents, rounding half-up (`to_cents("2.675") == 268`). Floats are rejected:
  `2.675` as a float is already `2.67499999...`, so the rounding decision
  would be made by binary noise instead of the commercial rule.
- `from_cents(cents)` / `format_cents(cents)` — back to a two-place
  `Decimal`, or a string like `$1,234.56` (`-$1,234.56` when negative).
- `split_bill(total_cents, people)` — split as evenly as possible; the
  remainder cents go one each to the first people, so the parts always sum
  back to the total exactly.
- `apply_discount_percent(cents, percent)` — percentage discount in cents,
  half-up, percent between 0 and 100.

## Results

Demo output:

```text
Float trap:
  0.1 + 0.2 = 0.30000000000000004
  sum of ten 0.10 (float) = 1.0

Integer cents:
  sum of ten 0.10 (cents) = $1.00
  to_cents('2.675') = 268 cents (half-up)

Split $100.00 between 3 people:
   $33.34
   $33.33
   $33.33
  parts sum back to $100.00

15% off $199.99 = $169.99
```

31 unit tests pass, covering parse and half-up rounding, rejection of
floats and invalid input, formatting, bill splits that always preserve the
total (including remainder distribution and error cases), and discounts.

## Lessons

- Integers are exact, so money stored in cents always adds up; the only
  rounding happens once, explicitly, at parse/discount time.
- `Decimal` is for the boundary (parsing and rounding rules), integer cents
  are for storage and arithmetic. That split keeps the code simple and fast.
- Rejecting `float` at the API boundary turns a silent precision bug into a
  loud `TypeError` at the call site.
- Float is still fine where exact decimal values do not matter — graphics,
  measurements, ML — just not where every cent must reconcile.
