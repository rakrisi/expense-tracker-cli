"""Read and write expenses and budgets in SQLite."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

EXPENSE_COLUMNS = "id, amount_cents, category, description, spent_on"


@dataclass(frozen=True)
class Expense:
    id: int
    amount_cents: int
    category: str
    description: str
    spent_on: str


def _to_expense(row: sqlite3.Row) -> Expense:
    return Expense(
        id=row["id"],
        amount_cents=row["amount_cents"],
        category=row["category"],
        description=row["description"],
        spent_on=row["spent_on"],
    )


def add_expense(
    connection: sqlite3.Connection,
    *,
    amount_cents: int,
    category: str,
    description: str,
    spent_on: str,
) -> int:
    cursor = connection.execute(
        "INSERT INTO expenses (amount_cents, category, description, spent_on) VALUES (?, ?, ?, ?)",
        (amount_cents, category, description, spent_on),
    )
    connection.commit()
    return int(cursor.lastrowid)


def get_expense(connection: sqlite3.Connection, expense_id: int) -> Optional[Expense]:
    row = connection.execute(
        f"SELECT {EXPENSE_COLUMNS} FROM expenses WHERE id = ?", (expense_id,)
    ).fetchone()
    return _to_expense(row) if row else None


def list_expenses(
    connection: sqlite3.Connection, month: Optional[str] = None
) -> List[Expense]:
    sql = f"SELECT {EXPENSE_COLUMNS} FROM expenses"
    params: Tuple[object, ...] = ()
    if month:
        sql += " WHERE substr(spent_on, 1, 7) = ?"
        params = (month,)
    sql += " ORDER BY spent_on DESC, id DESC"
    return [_to_expense(row) for row in connection.execute(sql, params)]


def delete_expense(connection: sqlite3.Connection, expense_id: int) -> bool:
    cursor = connection.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    connection.commit()
    return cursor.rowcount > 0


def set_budget(connection: sqlite3.Connection, category: str, amount_cents: int) -> None:
    connection.execute(
        """
        INSERT INTO budgets (category, amount_cents) VALUES (?, ?)
        ON CONFLICT(category) DO UPDATE SET
            amount_cents = excluded.amount_cents,
            updated_at = datetime('now')
        """,
        (category, amount_cents),
    )
    connection.commit()


def get_budget(connection: sqlite3.Connection, category: str) -> Optional[int]:
    row = connection.execute(
        "SELECT amount_cents FROM budgets WHERE category = ?", (category,)
    ).fetchone()
    return int(row["amount_cents"]) if row else None


def get_budgets(connection: sqlite3.Connection) -> Dict[str, int]:
    rows = connection.execute(
        "SELECT category, amount_cents FROM budgets ORDER BY category"
    )
    return {row["category"]: int(row["amount_cents"]) for row in rows}


def delete_budget(connection: sqlite3.Connection, category: str) -> bool:
    cursor = connection.execute("DELETE FROM budgets WHERE category = ?", (category,))
    connection.commit()
    return cursor.rowcount > 0


def category_totals(connection: sqlite3.Connection, month: str) -> List[Tuple[str, int]]:
    rows = connection.execute(
        """
        SELECT category, SUM(amount_cents) AS total
        FROM expenses
        WHERE substr(spent_on, 1, 7) = ?
        GROUP BY category
        ORDER BY total DESC, category
        """,
        (month,),
    )
    return [(row["category"], int(row["total"])) for row in rows]


def category_spent(connection: sqlite3.Connection, category: str, month: str) -> int:
    row = connection.execute(
        """
        SELECT COALESCE(SUM(amount_cents), 0) AS total
        FROM expenses
        WHERE category = ? AND substr(spent_on, 1, 7) = ?
        """,
        (category, month),
    ).fetchone()
    return int(row["total"])


def month_total(connection: sqlite3.Connection, month: str) -> int:
    row = connection.execute(
        """
        SELECT COALESCE(SUM(amount_cents), 0) AS total
        FROM expenses
        WHERE substr(spent_on, 1, 7) = ?
        """,
        (month,),
    ).fetchone()
    return int(row["total"])


def month_count(connection: sqlite3.Connection, month: str) -> int:
    row = connection.execute(
        "SELECT COUNT(*) AS entries FROM expenses WHERE substr(spent_on, 1, 7) = ?",
        (month,),
    ).fetchone()
    return int(row["entries"])


def category_overview(connection: sqlite3.Connection) -> List[Tuple[str, int, int]]:
    rows = connection.execute(
        """
        SELECT category, COUNT(*) AS entries, SUM(amount_cents) AS total
        FROM expenses
        GROUP BY category
        ORDER BY total DESC, category
        """
    )
    return [
        (row["category"], int(row["entries"]), int(row["total"])) for row in rows
    ]
