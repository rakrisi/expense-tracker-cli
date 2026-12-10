import csv
import os
import tempfile
import unittest

from expense_tracker import database, reports, storage


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.connection = database.connect(
            os.path.join(self.temp_dir.name, "test.db")
        )
        self.addCleanup(self.connection.close)
        database.initialize(self.connection)

        for amount, category, spent_on in [
            (1000, "food", "2026-12-01"),
            (550, "food", "2026-12-05"),
            (2000, "transport", "2026-12-02"),
        ]:
            storage.add_expense(
                self.connection,
                amount_cents=amount,
                category=category,
                description="",
                spent_on=spent_on,
            )
        storage.set_budget(self.connection, "food", 2000)
        storage.set_budget(self.connection, "rent", 50000)

    def test_build_summary_combines_spending_and_budgets(self):
        summary = reports.build_summary(self.connection, "2026-12")

        self.assertEqual(summary["month"], "2026-12")
        self.assertEqual(summary["label"], "December 2026")
        self.assertEqual(summary["total_cents"], 3550)
        self.assertEqual(summary["budget_cents"], 52000)
        self.assertEqual(summary["expense_count"], 3)

        rows = {
            row["category"]: row
            for row in summary["rows"]
        }
        self.assertEqual(rows["food"]["remaining_cents"], 450)
        self.assertEqual(rows["transport"]["budget_cents"], None)
        self.assertEqual(rows["rent"]["spent_cents"], 0)

    def test_build_summary_for_empty_month(self):
        summary = reports.build_summary(self.connection, "2026-01")
        self.assertEqual(summary["total_cents"], 0)
        self.assertEqual(summary["expense_count"], 0)

    def test_render_summary_contains_totals(self):
        text = reports.render_summary(
            reports.build_summary(self.connection, "2026-12")
        )
        self.assertIn("December 2026", text)
        self.assertIn("$35.50", text)
        self.assertIn("$4.50", text)
        self.assertIn("food", text)

    def test_render_empty_summary(self):
        empty_db = os.path.join(self.temp_dir.name, "empty.db")
        connection = database.connect(empty_db)
        self.addCleanup(connection.close)
        database.initialize(connection)

        text = reports.render_summary(reports.build_summary(connection, "2026-01"))
        self.assertIn("No expenses recorded", text)

    def test_export_month_csv(self):
        output = os.path.join(self.temp_dir.name, "december.csv")
        count, path = reports.export_month_csv(self.connection, "2026-12", output)

        self.assertEqual(count, 3)
        with path.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.reader(handle))

        self.assertEqual(rows[0], ["date", "category", "description", "amount"])
        self.assertEqual(rows[1], ["2026-12-01", "food", "", "10.00"])
        self.assertEqual(rows[2], ["2026-12-02", "transport", "", "20.00"])
        self.assertEqual(rows[3], ["2026-12-05", "food", "", "5.50"])

    def test_export_creates_missing_directory(self):
        output = os.path.join(self.temp_dir.name, "nested", "reports", "dec.csv")
        count, path = reports.export_month_csv(self.connection, "2026-12", output)
        self.assertEqual(count, 3)
        self.assertTrue(path.exists())

    def test_format_table_aligns_columns(self):
        text = reports.format_table(["Name", "Value"], [["a", "1"], ["long", "22"]])
        lines = text.splitlines()
        self.assertEqual(lines[0].split(), ["Name", "Value"])
        self.assertEqual(lines[1].split(), ["----", "-----"])
        self.assertTrue(lines[2].startswith("a"))
        self.assertTrue(lines[3].startswith("long"))


if __name__ == "__main__":
    unittest.main()
