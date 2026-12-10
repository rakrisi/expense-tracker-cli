import os
import tempfile
import unittest

from expense_tracker import database, storage


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.connection = database.connect(
            os.path.join(self.temp_dir.name, "test.db")
        )
        self.addCleanup(self.connection.close)
        database.initialize(self.connection)

    def add(self, amount, category, spent_on, description=""):
        return storage.add_expense(
            self.connection,
            amount_cents=amount,
            category=category,
            description=description,
            spent_on=spent_on,
        )

    def test_add_and_fetch_expense(self):
        expense_id = self.add(1250, "food", "2026-12-10", "Lunch")
        expense = storage.get_expense(self.connection, expense_id)

        self.assertEqual(expense.amount_cents, 1250)
        self.assertEqual(expense.category, "food")
        self.assertEqual(expense.description, "Lunch")
        self.assertEqual(expense.spent_on, "2026-12-10")

    def test_list_expenses_filters_by_month(self):
        self.add(1000, "food", "2026-11-30")
        self.add(2000, "food", "2026-12-01")
        self.add(3000, "transport", "2026-12-02")

        december = storage.list_expenses(self.connection, month="2026-12")
        self.assertEqual(len(december), 2)
        self.assertEqual({expense.category for expense in december}, {"food", "transport"})

        everything = storage.list_expenses(self.connection)
        self.assertEqual(len(everything), 3)

    def test_list_expenses_orders_newest_first(self):
        self.add(100, "food", "2026-12-01")
        self.add(200, "food", "2026-12-10")

        expenses = storage.list_expenses(self.connection)
        self.assertEqual(expenses[0].spent_on, "2026-12-10")

    def test_delete_expense(self):
        expense_id = self.add(1250, "food", "2026-12-10")

        self.assertTrue(storage.delete_expense(self.connection, expense_id))
        self.assertIsNone(storage.get_expense(self.connection, expense_id))
        self.assertFalse(storage.delete_expense(self.connection, expense_id))

    def test_budget_upsert_and_delete(self):
        self.assertIsNone(storage.get_budget(self.connection, "food"))

        storage.set_budget(self.connection, "food", 15000)
        self.assertEqual(storage.get_budget(self.connection, "food"), 15000)

        storage.set_budget(self.connection, "food", 20000)
        self.assertEqual(storage.get_budgets(self.connection), {"food": 20000})

        self.assertTrue(storage.delete_budget(self.connection, "food"))
        self.assertEqual(storage.get_budgets(self.connection), {})
        self.assertFalse(storage.delete_budget(self.connection, "food"))

    def test_totals(self):
        self.add(1000, "food", "2026-12-01")
        self.add(550, "food", "2026-12-05")
        self.add(2000, "transport", "2026-12-02")
        self.add(999, "food", "2026-11-15")

        self.assertEqual(
            storage.category_totals(self.connection, "2026-12"),
            [("transport", 2000), ("food", 1550)],
        )
        self.assertEqual(storage.category_spent(self.connection, "food", "2026-12"), 1550)
        self.assertEqual(storage.category_spent(self.connection, "food", "2026-10"), 0)
        self.assertEqual(storage.month_total(self.connection, "2026-12"), 3550)
        self.assertEqual(storage.month_count(self.connection, "2026-12"), 3)
        self.assertEqual(
            storage.category_overview(self.connection),
            [("food", 3, 2549), ("transport", 1, 2000)],
        )


if __name__ == "__main__":
    unittest.main()
