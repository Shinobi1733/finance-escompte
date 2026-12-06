import unittest
from datetime import date
from decimal import Decimal

from finance import (
    Bill,
    calculate_statement,
    compare_discount_methods,
    replacement_maturity_days,
    replacement_nominal,
    weighted_average_days,
)


class CalculateStatementTests(unittest.TestCase):
    def test_course_day_count_and_discount_formula(self):
        bill = Bill(
            reference="A1",
            bank="BIAT",
            nominal=Decimal("810"),
            maturity=date(2026, 5, 14),
            bank_days=1,
        )

        result = calculate_statement(
            [bill],
            date(2026, 4, 25),
            Decimal("9.5"),
            Decimal("0.5"),
            Decimal("18"),
        )

        self.assertEqual(result.lines[0].agio_days, 20)
        self.assertEqual(result.lines[0].discount, Decimal("4.275"))
        self.assertEqual(result.lines[0].endorsement_commission, Decimal("0.225"))
        self.assertEqual(result.lines[0].vat, Decimal("0.000"))
        self.assertEqual(result.net_proceeds, Decimal("805.500"))

    def test_fixed_commission_vat_and_statement_totals(self):
        bills = [
            Bill("A1", "BIAT", Decimal("810"), date(2026, 5, 14), 0, Decimal("1.000")),
            Bill("A2", "STB", Decimal("954"), date(2026, 6, 23), 0, Decimal("1.200")),
        ]

        result = calculate_statement(
            bills,
            date(2026, 4, 25),
            Decimal("9.5"),
            Decimal("0.5"),
            Decimal("18"),
        )

        self.assertEqual(result.total_fixed_commission, Decimal("2.200"))
        self.assertEqual(result.total_vat, Decimal("0.396"))
        self.assertEqual(result.total_agios, sum(
            (line.total_agios for line in result.lines), Decimal("0")
        ))
        self.assertEqual(
            result.net_proceeds,
            result.total_nominal - result.total_agios,
        )

    def test_td02_bank_statement_example(self):
        bills = [
            Bill("2523", "X", Decimal("41000"), date(2026, 5, 31), 3, Decimal("12")),
            Bill("2524", "M", Decimal("9600"), date(2026, 6, 30), 3, Decimal("6")),
        ]

        result = calculate_statement(
            bills,
            date(2026, 4, 14),
            Decimal("10"),
            Decimal("0.6"),
            Decimal("18"),
        )

        self.assertEqual(result.total_discount, Decimal("782.777"))
        self.assertEqual(result.total_endorsement_commission, Decimal("46.967"))
        self.assertEqual(result.total_vat, Decimal("3.240"))
        self.assertEqual(result.total_agios, Decimal("850.984"))
        self.assertEqual(result.net_proceeds, Decimal("49749.016"))

    def test_rejects_maturity_before_discount_date(self):
        bill = Bill("A1", "", Decimal("100"), date(2026, 4, 24))

        with self.assertRaisesRegex(ValueError, "l'échéance ne peut pas précéder"):
            calculate_statement(
                [bill],
                date(2026, 4, 25),
                Decimal("5"),
                Decimal("0"),
                Decimal("18"),
            )

    def test_commercial_and_rational_discount_and_return_rate(self):
        result = compare_discount_methods(Decimal("10750"), Decimal("14"), 180)

        self.assertEqual(result.commercial_discount, Decimal("752.500"))
        self.assertEqual(result.commercial_net, Decimal("9997.500"))
        self.assertEqual(result.rational_value, Decimal("10046.729"))
        self.assertEqual(result.rational_discount, Decimal("703.271"))
        self.assertEqual(result.cost_rate_percent, Decimal("15.263"))

    def test_average_maturity_and_equivalent_replacement(self):
        reference = date(2026, 4, 25)
        bills = [
            Bill("E1", "", Decimal("41000"), date(2026, 5, 31)),
            Bill("E2", "", Decimal("9600"), date(2026, 6, 30)),
        ]

        average_days = weighted_average_days(bills, reference)
        equivalent_nominal = replacement_nominal(
            bills, reference, Decimal("10.6"), date(2026, 6, 15)
        )
        solved_days = replacement_maturity_days(
            bills, reference, Decimal("10.6"), Decimal("50600")
        )

        self.assertEqual(average_days, Decimal("2109600") / Decimal("50600"))
        self.assertEqual(equivalent_nominal, Decimal("50740.798"))
        self.assertEqual(solved_days.quantize(Decimal("0.001")), Decimal("41.692"))

    def test_rejects_discount_rate_over_one_hundred_percent(self):
        with self.assertRaisesRegex(ValueError, "taux d'escompte"):
            compare_discount_methods(Decimal("1000"), Decimal("101"), 30)


if __name__ == "__main__":
    unittest.main()
