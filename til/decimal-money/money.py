"""TIL: never do money math with float -- use integer cents or Decimal.

Floats are binary fractions, so most decimal amounts cannot be represented
exactly: ``0.1 + 0.2 == 0.30000000000000004``. Small errors like that pile up
in totals, discounts, and bill splits until the books no longer balance.

The safe pattern used here:

- Store and add money as an integer number of cents (the smallest unit).
  Integers are exact, so sums always balance.
- Parse human input through ``decimal.Decimal`` with an explicit rounding
  mode (``ROUND_HALF_UP``, the usual commercial rule) instead of letting a
  float silently decide.
- Refuse ``float`` inputs outright, so an inexact value can never sneak in.

Standard library only, Python 3.9+.
"""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

_CENT = Decimal("0.01")


def to_cents(amount):
    """Convert a decimal amount (str, int, or Decimal) to integer cents.

    Rounds half-up to the nearest cent, e.g. ``to_cents("2.675") == 268``.
    Floats are rejected: by the time a value is a float it may already be
    inexact (``2.675`` as a float is really 2.67499999...).
    """
    if isinstance(amount, bool) or isinstance(amount, float):
        raise TypeError("money must be str, int, or Decimal, not float")
    try:
        value = Decimal(amount)
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("not a valid money amount: %r" % (amount,))
    if not value.is_finite():
        raise ValueError("money amount must be finite: %r" % (amount,))
    rounded = value.quantize(_CENT, rounding=ROUND_HALF_UP)
    return int(rounded * 100)


def from_cents(cents):
    """Convert integer cents back to a Decimal amount with two places."""
    if isinstance(cents, bool) or not isinstance(cents, int):
        raise TypeError("cents must be an int")
    return (Decimal(cents) / 100).quantize(_CENT)


def format_cents(cents, symbol="$"):
    """Format integer cents as e.g. ``$1,234.56`` (``-$1,234.56`` if negative)."""
    value = from_cents(cents)
    sign = "-" if value < 0 else ""
    return "%s%s%s" % (sign, symbol, format(abs(value), ",.2f"))


def split_bill(total_cents, people):
    """Split ``total_cents`` between ``people`` as evenly as possible.

    The remainder cents go one each to the first people, so the parts always
    sum back to the total exactly -- no cent is created or lost.
    """
    if isinstance(total_cents, bool) or not isinstance(total_cents, int):
        raise TypeError("total_cents must be an int")
    if isinstance(people, bool) or not isinstance(people, int) or people < 1:
        raise ValueError("people must be a positive int")
    base, remainder = divmod(total_cents, people)
    # divmod floors, so remainder is always in [0, people) even for
    # negative totals, and base * people + remainder == total_cents.
    return [base + 1 if i < remainder else base for i in range(people)]


def apply_discount_percent(cents, percent):
    """Return the price in cents after a percentage discount, half-up.

    ``percent`` may be str/int/Decimal (e.g. "12.5" for 12.5% off) and must
    be between 0 and 100 inclusive.
    """
    if isinstance(cents, bool) or not isinstance(cents, int):
        raise TypeError("cents must be an int")
    if isinstance(percent, bool) or isinstance(percent, float):
        raise TypeError("percent must be str, int, or Decimal, not float")
    try:
        pct = Decimal(percent)
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("not a valid percent: %r" % (percent,))
    if not pct.is_finite() or pct < 0 or pct > 100:
        raise ValueError("percent must be between 0 and 100")
    discounted = Decimal(cents) * (Decimal(100) - pct) / Decimal(100)
    return int(discounted.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _demo():
    print("Float trap:")
    print("  0.1 + 0.2 =", 0.1 + 0.2)
    print("  sum of ten 0.10 (float) =", sum([0.10] * 10))
    print()
    print("Integer cents:")
    total = sum(to_cents("0.10") for _ in range(10))
    print("  sum of ten 0.10 (cents) =", format_cents(total))
    print("  to_cents('2.675') =", to_cents("2.675"), "cents (half-up)")
    print()
    bill = to_cents("100.00")
    shares = split_bill(bill, 3)
    print("Split %s between 3 people:" % format_cents(bill))
    for share in shares:
        print("  ", format_cents(share))
    print("  parts sum back to", format_cents(sum(shares)))
    print()
    price = to_cents("199.99")
    print(
        "15%% off %s = %s"
        % (format_cents(price), format_cents(apply_discount_percent(price, "15")))
    )


if __name__ == "__main__":
    _demo()
