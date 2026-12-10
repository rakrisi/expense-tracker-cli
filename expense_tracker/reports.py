"""Monthly summaries, table rendering, and CSV export."""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from . import storage
from .utils import format_amount, format_money, month_label


def build_summary(connection: sqlite3.Connection, month: str) -> Dict[str, object]:
    """Collect per-category totals and compare them with budgets."""
    totals = dict(storage.category_totals(connection, month))
    budgets = storage.get_budgets(connection)

    categories = list(totals)
    categories.extend(category for category in budgets if category not in totals)
    categories.sort(key=lambda category: (-totals.get(category, 0), category))

    rows: List[Dict[str, object]] = []
    for category in categories:
        spent = totals.get(category, 0)
        budget = budgets.get(category)
        rows.append(
            {
                "category": category,
                "spent_cents": spent,
                "budget_cents": budget,
                "remaining_cents": None if budget is None else budget - spent,
            }
        )

    return {
        "month": month,
        "label": month_label(month),
        "expense_count": storage.month_count(connection, month),
        "total_cents": sum(totals.values()),
        "budget_cents": sum(budgets.values()) if budgets else None,
        "rows": rows,
    }


def format_table(headers: Sequence[str], rows: Sequence[Sequence[object]]) -> str:
    """Render a simple aligned text table (first column left-aligned)."""
    widths = [len(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(str(cell)))

    def render(cells: Sequence[object]) -> str:
        parts = []
        for index, cell in enumerate(cells):
            text = str(cell)
            parts.append(text.ljust(widths[index]) if index == 0 else text.rjust(widths[index]))
        return "  ".join(parts).rstrip()

    lines = [render(headers), "  ".join("-" * width for width in widths)]
    lines.extend(render(row) for row in rows)
    return "\n".join(lines)


def render_summary(summary: Dict[str, object]) -> str:
    """Turn a summary dictionary into printable text."""
    lines = [f"{summary['label']} ({summary['month']})"]
    header = f"{summary['expense_count']} expense(s) | total {format_money(int(summary['total_cents']))}"
    if summary["budget_cents"]:
        header += f" | budgets {format_money(int(summary['budget_cents']))}"
    lines.append(header)
    lines.append("")

    rows = summary["rows"]
    if not rows:
        lines.append("No expenses recorded for this month.")
        return "\n".join(lines)

    table_rows = []
    for row in rows:
        budget = row["budget_cents"]
        remaining = row["remaining_cents"]
        table_rows.append(
            [
                row["category"],
                format_money(int(row["spent_cents"])),
                "-" if budget is None else format_money(int(budget)),
                "-" if remaining is None else format_money(int(remaining)),
            ]
        )

    lines.append(format_table(["Category", "Spent", "Budget", "Remaining"], table_rows))
    return "\n".join(lines)


def export_month_csv(
    connection: sqlite3.Connection, month: str, output_path: str
) -> Tuple[int, Path]:
    """Write one month of expenses to a CSV file and return (count, path)."""
    expenses = sorted(
        storage.list_expenses(connection, month=month),
        key=lambda expense: (expense.spent_on, expense.id),
    )
    path = Path(output_path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["date", "category", "description", "amount"])
        for expense in expenses:
            writer.writerow(
                [
                    expense.spent_on,
                    expense.category,
                    expense.description,
                    format_amount(expense.amount_cents),
                ]
            )

    return len(expenses), path.resolve()
