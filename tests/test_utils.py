import unittest

from expense_tracker.utils import (
    ValidationError,
    format_amount,
    format_money,
    normalize_category,
    parse_amount_to_cents,
    parse_date,
    parse_month,
)


class AmountTests(unittest.TestCase):
    def test_parses_common_input_formats(self):
        self.assertEqual(parse_amount_to_cents("12.50"), 1250)
        self.assertEqual(parse_amount_to_cents("12.5"), 1250)
        self.assertEqual(parse_amount_to_cents("$4"), 400)
        self.assertEqual(parse_amount_to_cents("1,200"), 120000)
        self.assertEqual(parse_amount_to_cents(" 0.07 "), 7)

    def test_rejects_invalid_amounts(self):
        for value in ["", "  ", "abc", "0", "-5", "1.005", "$"]:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    parse_amount_to_cents(value)


class FormattingTests(unittest.TestCase):
    def test_format_money(self):
        self.assertEqual(format_money(0), "$0.00")
        self.assertEqual(format_money(1250), "$12.50")
        self.assertEqual(format_money(123400), "$1,234.00")
        self.assertEqual(format_money(-500), "-$5.00")

    def test_format_amount_for_csv(self):
        self.assertEqual(format_amount(1250), "12.50")
        self.assertEqual(format_amount(7), "0.07")


class DateAndMonthTests(unittest.TestCase):
    def test_parse_date(self):
        self.assertEqual(parse_date("2026-12-10"), "2026-12-10")
        with self.assertRaises(ValidationError):
            parse_date("12/10/2026")
        with self.assertRaises(ValidationError):
            parse_date("2026-13-01")
        with self.assertRaises(ValidationError):
            parse_date("")

    def test_parse_month(self):
        self.assertEqual(parse_month("2026-12"), "2026-12")
        self.assertEqual(parse_month(" 2026-01 "), "2026-01")
        for value in ["2026-13", "2026-1", "26-12", "December"]:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    parse_month(value)


class CategoryTests(unittest.TestCase):
    def test_normalize_category(self):
        self.assertEqual(normalize_category("  FOOD "), "food")
        self.assertEqual(normalize_category("Public   Transport"), "public transport")
        with self.assertRaises(ValidationError):
            normalize_category("   ")


if __name__ == "__main__":
    unittest.main()
