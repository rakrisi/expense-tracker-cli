import contextlib
import io
import os
import tempfile
import unittest

from expense_tracker import cli


class CliTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.db_path = os.path.join(self.temp_dir.name, "expenses.db")

    def run_cli(self, *args):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = cli.main(["--db", self.db_path, *args])
        return code, stdout.getvalue(), stderr.getvalue()

    def test_add_list_and_summary_flow(self):
        code, out, _ = self.run_cli(
            "add", "12.50", "Food", "-d", "Campus lunch", "--date", "2026-12-10"
        )
        self.assertEqual(code, 0)
        self.assertIn("Added expense #1", out)
        self.assertIn("$12.50", out)
        self.assertIn("food", out)

        code, out, _ = self.run_cli("list", "--month", "2026-12")
        self.assertEqual(code, 0)
        self.assertIn("Campus lunch", out)
        self.assertIn("$12.50", out)

        code, out, _ = self.run_cli("summary", "--month", "2026-12")
        self.assertEqual(code, 0)
        self.assertIn("December 2026", out)
        self.assertIn("$12.50", out)

    def test_list_without_expenses(self):
        code, out, _ = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertIn("No expenses found", out)

    def test_invalid_amount_returns_error(self):
        code, _, err = self.run_cli("add", "abc", "food")
        self.assertEqual(code, 1)
        self.assertIn("not a valid amount", err)

    def test_invalid_date_returns_error(self):
        code, _, err = self.run_cli("add", "5", "food", "--date", "2026-13-01")
        self.assertEqual(code, 1)
        self.assertIn("YYYY-MM-DD", err)

    def test_budget_warning_when_over_limit(self):
        self.run_cli("budget", "set", "food", "10")
        code, out, _ = self.run_cli(
            "add", "12.50", "food", "--date", "2026-12-10"
        )
        self.assertEqual(code, 0)
        self.assertIn("over its $10.00 monthly budget", out)

    def test_budget_list_and_remove(self):
        self.run_cli("budget", "set", "food", "150")
        code, out, _ = self.run_cli("budget", "list")
        self.assertEqual(code, 0)
        self.assertIn("food", out)
        self.assertIn("$150.00", out)

        code, out, _ = self.run_cli("budget", "remove", "food")
        self.assertEqual(code, 0)
        self.assertIn("removed", out)

        code, _, err = self.run_cli("budget", "remove", "food")
        self.assertEqual(code, 1)
        self.assertIn("No budget set", err)

    def test_delete_existing_and_missing_expense(self):
        self.run_cli("add", "5.00", "food")
        code, out, _ = self.run_cli("delete", "1")
        self.assertEqual(code, 0)
        self.assertIn("Deleted expense #1", out)

        code, _, err = self.run_cli("delete", "99")
        self.assertEqual(code, 1)
        self.assertIn("No expense with id 99", err)

    def test_export_creates_csv(self):
        self.run_cli("add", "10", "food", "--date", "2026-12-01")
        self.run_cli("add", "20", "transport", "--date", "2026-12-02")
        output = os.path.join(self.temp_dir.name, "dec.csv")

        code, out, _ = self.run_cli(
            "export", "--month", "2026-12", "--output", output
        )
        self.assertEqual(code, 0)
        self.assertIn("Exported 2 expense(s)", out)
        self.assertTrue(os.path.exists(output))

        with open(output, encoding="utf-8") as handle:
            contents = handle.read()
        self.assertIn("date,category,description,amount", contents)
        self.assertIn("2026-12-01,food,,10.00", contents)

    def test_category_normalization_and_aggregation(self):
        self.run_cli("add", "5", "Food")
        self.run_cli("add", "7", "FOOD")
        code, out, _ = self.run_cli("categories")
        self.assertEqual(code, 0)
        self.assertIn("food", out)
        self.assertIn("2", out)
        self.assertIn("$12.00", out)

    def test_duplicate_category_input_is_merged(self):
        self.run_cli("add", "5", "  public   transport ")
        code, out, _ = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertIn("public transport", out)


if __name__ == "__main__":
    unittest.main()
