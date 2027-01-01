"""Tests for money.py -- integer cents / Decimal instead of float.

Run from this directory with either:
    python3 -m unittest test_money -v
    python3 test_money.py
"""

import unittest
from decimal import Decimal

from money import (
    apply_discount_percent,
    format_cents,
    from_cents,
    split_bill,
    to_cents,
)


class TestToCents(unittest.TestCase):
    def test_parses_string_amounts(self):
        self.assertEqual(to_cents("0.10"), 10)
        self.assertEqual(to_cents("19.99"), 1999)
        self.assertEqual(to_cents("100.00"), 10000)

    def test_parses_int_and_decimal(self):
        self.assertEqual(to_cents(7), 700)
        self.assertEqual(to_cents(Decimal("3.50")), 350)

    def test_zero_and_negative_amounts(self):
        self.assertEqual(to_cents("0"), 0)
        self.assertEqual(to_cents("-12.34"), -1234)

    def test_rounds_half_up_not_bankers(self):
        # The classic float trap value: as a string it is exactly 2.675,
        # so commercial half-up rounding gives 268 cents, not 267.
        self.assertEqual(to_cents("2.675"), 268)
        self.assertEqual(to_cents("1.005"), 101)
        self.assertEqual(to_cents("0.125"), 13)

    def test_rounds_down_below_half_a_cent(self):
        self.assertEqual(to_cents("2.674"), 267)
        self.assertEqual(to_cents("0.124"), 12)

    def test_negative_ties_round_away_from_zero(self):
        self.assertEqual(to_cents("-1.005"), -101)

    def test_rejects_float(self):
        with self.assertRaises(TypeError):
            to_cents(0.1)
        with self.assertRaises(TypeError):
            to_cents(19.99)

    def test_rejects_bool(self):
        with self.assertRaises(TypeError):
            to_cents(True)

    def test_rejects_invalid_input(self):
        for bad in ("abc", "", None, [1]):
            with self.assertRaises((TypeError, ValueError)):
                to_cents(bad)

    def test_rejects_non_finite_amounts(self):
        for bad in ("NaN", "Infinity", "-Infinity"):
            with self.assertRaises(ValueError):
                to_cents(bad)


class TestFromAndFormatCents(unittest.TestCase):
    def test_from_cents(self):
        self.assertEqual(from_cents(0), Decimal("0.00"))
        self.assertEqual(from_cents(1999), Decimal("19.99"))
        self.assertEqual(from_cents(-505), Decimal("-5.05"))

    def test_from_cents_rejects_non_int(self):
        for bad in (19.99, "1999", True, None):
            with self.assertRaises(TypeError):
                from_cents(bad)

    def test_format_cents(self):
        self.assertEqual(format_cents(0), "$0.00")
        self.assertEqual(format_cents(5), "$0.05")
        self.assertEqual(format_cents(123456), "$1,234.56")
        self.assertEqual(format_cents(100000000), "$1,000,000.00")

    def test_format_cents_negative_and_custom_symbol(self):
        self.assertEqual(format_cents(-123456), "-$1,234.56")
        self.assertEqual(format_cents(2500, symbol="Rp"), "Rp25.00")

    def test_round_trip(self):
        for cents in (0, 1, 99, 100, 123456, -98765):
            self.assertEqual(to_cents(from_cents(cents)), cents)


class TestSplitBill(unittest.TestCase):
    def test_even_split(self):
        self.assertEqual(split_bill(9000, 3), [3000, 3000, 3000])

    def test_remainder_cents_go_to_first_people(self):
        self.assertEqual(split_bill(10000, 3), [3334, 3333, 3333])
        self.assertEqual(split_bill(100, 7), [15, 15, 14, 14, 14, 14, 14])

    def test_parts_always_sum_back_to_total(self):
        for total in (0, 1, 99, 100, 10001, 999999, -100, -10001):
            for people in (1, 2, 3, 7, 13):
                parts = split_bill(total, people)
                self.assertEqual(len(parts), people)
                self.assertEqual(sum(parts), total)

    def test_shares_differ_by_at_most_one_cent(self):
        parts = split_bill(10001, 6)
        self.assertLessEqual(max(parts) - min(parts), 1)

    def test_single_person_gets_everything(self):
        self.assertEqual(split_bill(4242, 1), [4242])

    def test_rejects_invalid_people(self):
        for bad in (0, -3, 2.5, "3", True):
            with self.assertRaises((TypeError, ValueError)):
                split_bill(1000, bad)

    def test_rejects_non_int_total(self):
        for bad in (10.0, "1000", False):
            with self.assertRaises(TypeError):
                split_bill(bad, 2)


class TestApplyDiscountPercent(unittest.TestCase):
    def test_no_discount_and_full_discount(self):
        self.assertEqual(apply_discount_percent(1999, "0"), 1999)
        self.assertEqual(apply_discount_percent(1999, "100"), 0)

    def test_typical_discount(self):
        # 15% off $199.99 = $169.9915 -> $169.99
        self.assertEqual(apply_discount_percent(19999, "15"), 16999)
        self.assertEqual(apply_discount_percent(10000, 10), 9000)

    def test_fractional_percent(self):
        # 12.5% off $80.00 = $70.00 exactly
        self.assertEqual(apply_discount_percent(8000, "12.5"), 7000)
        self.assertEqual(
            apply_discount_percent(8000, Decimal("12.5")), 7000
        )

    def test_discount_rounds_half_up_to_whole_cent(self):
        # 5% off $10.50 = 997.5 cents -> 998, never 997.
        self.assertEqual(apply_discount_percent(1050, "5"), 998)

    def test_rejects_out_of_range_percent(self):
        for bad in ("-1", "100.01", "NaN"):
            with self.assertRaises(ValueError):
                apply_discount_percent(1000, bad)

    def test_rejects_float_percent_and_float_cents(self):
        with self.assertRaises(TypeError):
            apply_discount_percent(1000, 12.5)
        with self.assertRaises(TypeError):
            apply_discount_percent(10.0, "10")


class TestWhyNotFloat(unittest.TestCase):
    def test_float_trap_is_real(self):
        # Documents the problem this module exists to avoid.
        self.assertNotEqual(0.1 + 0.2, 0.3)

    def test_cents_add_up_exactly(self):
        total = sum(to_cents("0.10") for _ in range(10))
        self.assertEqual(total, 100)
        self.assertEqual(format_cents(total), "$1.00")

    def test_demo_scenario_end_to_end(self):
        bill = to_cents("100.00")
        shares = split_bill(bill, 3)
        self.assertEqual(
            [format_cents(share) for share in shares],
            ["$33.34", "$33.33", "$33.33"],
        )
        price = to_cents("199.99")
        self.assertEqual(
            format_cents(apply_discount_percent(price, "15")), "$169.99"
        )


if __name__ == "__main__":
    unittest.main()
