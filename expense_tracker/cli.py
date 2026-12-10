"""Command-line interface for the expense tracker."""

from __future__ import annotations

import argparse
import os
import sqlite3
import sys
from typing import List, Optional

from . import database, reports, storage
from .utils import (
    ValidationError,
    current_month,
    format_money,
    normalize_category,
    parse_amount_to_cents,
    parse_date,
    parse_month,
    today_iso,
)

EXAMPLES = """examples:
  expense add 12.50 food -d "Campus lunch"
  expense add 40 transport -d "Bus pass" --date 2026-12-01
  expense list --month 2026-12
  expense budget set food 150
  expense budget list
  expense summary
  expense export --month 2026-12 -o december.csv
  expense delete 3
"""


def positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{value}' is not a whole number") from None
    if number < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return number


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="expense",
        description="Track expenses, budgets, and monthly CSV reports in your terminal.",
        epilog=EXAMPLES,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--db",
        default=os.environ.get("EXPENSE_TRACKER_DB") or database.DEFAULT_DB_PATH,
        help="SQLite database file (default: expenses.db, or $EXPENSE_TRACKER_DB)",
    )

    subparsers = parser.add_subparsers(dest="command", metavar="command")
    subparsers.required = True

    add_parser = subparsers.add_parser("add", help="record an expense")
    add_parser.add_argument("amount", help="amount spent, for example 12.50")
    add_parser.add_argument("category", help="category, for example food or transport")
    add_parser.add_argument("-d", "--description", default="", help="optional note")
    add_parser.add_argument("--date", help="date in YYYY-MM-DD (default: today)")
    add_parser.set_defaults(func=cmd_add)

    list_parser = subparsers.add_parser("list", help="list expenses")
    list_parser.add_argument("--month", help="filter by month in YYYY-MM format")
    list_parser.add_argument(
        "--limit", type=positive_int, default=20, help="maximum rows to show (default: 20)"
    )
    list_parser.set_defaults(func=cmd_list)

    delete_parser = subparsers.add_parser("delete", help="delete an expense by id")
    delete_parser.add_argument("id", type=int, help="expense id from the list command")
    delete_parser.set_defaults(func=cmd_delete)

    budget_parser = subparsers.add_parser("budget", help="manage monthly category budgets")
    budget_sub = budget_parser.add_subparsers(dest="budget_command", metavar="action")
    budget_sub.required = True

    budget_set = budget_sub.add_parser("set", help="set or update a category budget")
    budget_set.add_argument("category")
    budget_set.add_argument("amount", help="monthly limit, for example 150")
    budget_set.set_defaults(func=cmd_budget_set)

    budget_list = budget_sub.add_parser("list", help="show budgets and this month's spending")
    budget_list.set_defaults(func=cmd_budget_list)

    budget_remove = budget_sub.add_parser("remove", help="remove a category budget")
    budget_remove.add_argument("category")
    budget_remove.set_defaults(func=cmd_budget_remove)

    summary_parser = subparsers.add_parser("summary", help="show a monthly spending summary")
    summary_parser.add_argument("--month", help="month in YYYY-MM format (default: this month)")
    summary_parser.set_defaults(func=cmd_summary)

    export_parser = subparsers.add_parser("export", help="export a month to CSV")
    export_parser.add_argument("--month", help="month in YYYY-MM format (default: this month)")
    export_parser.add_argument(
        "-o", "--output", help="output file (default: expenses-YYYY-MM.csv)"
    )
    export_parser.set_defaults(func=cmd_export)

    categories_parser = subparsers.add_parser(
        "categories", help="show all categories in use"
    )
    categories_parser.set_defaults(func=cmd_categories)

    return parser


def cmd_add(connection: sqlite3.Connection, args: argparse.Namespace) -> int:
    amount = parse_amount_to_cents(args.amount)
    category = normalize_category(args.category)
    spent_on = parse_date(args.date) if args.date else today_iso()

    expense_id = storage.add_expense(
        connection,
        amount_cents=amount,
        category=category,
        description=args.description.strip(),
        spent_on=spent_on,
    )
    print(f"Added expense #{expense_id}: {format_money(amount)} for {category} on {spent_on}")

    budget = storage.get_budget(connection, category)
    if budget is not None:
        spent = storage.category_spent(connection, category, spent_on[:7])
        if spent > budget:
            over = format_money(spent - budget)
            print(f"warning: {category} is {over} over its {format_money(budget)} monthly budget.")
    return 0


def cmd_list(connection: sqlite3.Connection, args: argparse.Namespace) -> int:
    month = parse_month(args.month) if args.month else None
    expenses = storage.list_expenses(connection, month=month)
    if not expenses:
        print(f"No expenses found for {month}." if month else "No expenses found.")
        return 0

    shown = expenses[: args.limit]
    rows = [
        [
            expense.id,
            expense.spent_on,
            expense.category,
            format_money(expense.amount_cents),
            expense.description,
        ]
        for expense in shown
    ]
    print(reports.format_table(["ID", "Date", "Category", "Amount", "Description"], rows))

    total = sum(expense.amount_cents for expense in shown)
    print(f"\n{len(shown)} of {len(expenses)} expense(s) shown, total {format_money(total)}")
    return 0


def cmd_delete(connection: sqlite3.Connection, args: argparse.Namespace) -> int:
    expense = storage.get_expense(connection, args.id)
    if expense is None:
        print(f"No expense with id {args.id}.", file=sys.stderr)
        return 1

    storage.delete_expense(connection, args.id)
    print(
        f"Deleted expense #{expense.id}: {format_money(expense.amount_cents)} "
        f"for {expense.category} on {expense.spent_on}"
    )
    return 0


def cmd_budget_set(connection: sqlite3.Connection, args: argparse.Namespace) -> int:
    amount = parse_amount_to_cents(args.amount)
    category = normalize_category(args.category)
    storage.set_budget(connection, category, amount)
    print(f"Budget for {category} set to {format_money(amount)} per month.")
    return 0


def cmd_budget_list(connection: sqlite3.Connection, args: argparse.Namespace) -> int:
    budgets = storage.get_budgets(connection)
    if not budgets:
        print("No budgets set yet. Try: expense budget set food 150")
        return 0

    month = current_month()
    rows = []
    for category in sorted(budgets):
        budget = budgets[category]
        spent = storage.category_spent(connection, category, month)
        rows.append(
            [
                category,
                format_money(budget),
                format_money(spent),
                format_money(budget - spent),
            ]
        )

    print(reports.format_table(["Category", "Budget", "Spent", "Remaining"], rows))
    print(f"\nSpending shown for {month}.")
    return 0


def cmd_budget_remove(connection: sqlite3.Connection, args: argparse.Namespace) -> int:
    category = normalize_category(args.category)
    if not storage.delete_budget(connection, category):
        print(f"No budget set for '{category}'.", file=sys.stderr)
        return 1
    print(f"Budget for {category} removed.")
    return 0


def cmd_summary(connection: sqlite3.Connection, args: argparse.Namespace) -> int:
    month = parse_month(args.month) if args.month else current_month()
    print(reports.render_summary(reports.build_summary(connection, month)))
    return 0


def cmd_export(connection: sqlite3.Connection, args: argparse.Namespace) -> int:
    month = parse_month(args.month) if args.month else current_month()
    output = args.output or f"expenses-{month}.csv"
    count, path = reports.export_month_csv(connection, month, output)
    print(f"Exported {count} expense(s) for {month} to {path}")
    print(f"Total exported: {format_money(storage.month_total(connection, month))}")
    return 0


def cmd_categories(connection: sqlite3.Connection, args: argparse.Namespace) -> int:
    overview = storage.category_overview(connection)
    if not overview:
        print("No expenses recorded yet.")
        return 0

    budgets = storage.get_budgets(connection)
    rows = [
        [
            category,
            count,
            format_money(total),
            format_money(budgets[category]) if category in budgets else "-",
        ]
        for category, count, total in overview
    ]
    print(reports.format_table(["Category", "Expenses", "Total", "Budget"], rows))
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        connection = database.connect(args.db)
    except sqlite3.Error as exc:
        print(f"error: could not open database '{args.db}': {exc}", file=sys.stderr)
        return 1

    try:
        database.initialize(connection)
        return args.func(connection, args)
    except ValidationError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except sqlite3.Error as exc:
        print(f"error: database problem: {exc}", file=sys.stderr)
        return 1
    finally:
        connection.close()


if __name__ == "__main__":
    sys.exit(main())
