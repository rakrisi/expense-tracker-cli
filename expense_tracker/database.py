"""SQLite connection handling and schema setup."""

from __future__ import annotations

import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = "expenses.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS expenses (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    category     TEXT    NOT NULL,
    description  TEXT    NOT NULL DEFAULT '',
    spent_on     TEXT    NOT NULL,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_expenses_spent_on ON expenses (spent_on);
CREATE INDEX IF NOT EXISTS idx_expenses_category ON expenses (category);

CREATE TABLE IF NOT EXISTS budgets (
    category     TEXT    PRIMARY KEY,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    updated_at   TEXT    NOT NULL DEFAULT (datetime('now'))
);
"""


def connect(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open the database, creating its parent directory when needed."""
    path = Path(db_path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(path))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize(connection: sqlite3.Connection) -> None:
    """Create tables and indexes if they do not exist yet."""
    connection.executescript(SCHEMA)
    connection.commit()
