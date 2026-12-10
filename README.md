# Personal Expense Tracker CLI

A beginner-friendly Python command-line app for logging daily college expenses,
setting monthly category budgets, and exporting CSV reports. Everything is stored
in a single SQLite file and built only with the Python standard library.

- Log expenses with an amount, category, optional note, and date
- List expenses, filtered by month
- Set a monthly budget per category and get a warning when you go over
- See a monthly summary with category totals and budget status
- Export any month to CSV
- Delete expenses and budgets, and inspect categories in use

## What you will learn

- Structuring a Python CLI with `argparse` subcommands
- Writing safe, parameterized SQLite queries
- Storing money as integer cents instead of floats
- Aggregating data with `GROUP BY` and exporting formatted CSV
- Testing CLI behavior with `unittest`

## Requirements

- Python 3.9 or newer
- No third-party packages

## Quick start

From the project root:

```bash
python3 main.py --help

python3 main.py add 12.50 food -d "Campus lunch"
python3 main.py add 40 transport -d "Monthly bus pass" --date 2026-12-01
python3 main.py budget set food 150
python3 main.py summary
```

On Windows, use `python` instead of `python3`.

You can also run the package directly, or install a `expense` command:

```bash
python3 -m expense_tracker add 4.75 coffee

# optional: install the `expense` command (pip 21.3+)
python3 -m pip install -e .
expense list
```

## Commands

| Command | Description |
| --- | --- |
| `add AMOUNT CATEGORY [-d NOTE] [--date YYYY-MM-DD]` | Record an expense (date defaults to today) |
| `list [--month YYYY-MM] [--limit N]` | Show recent expenses, newest first |
| `delete ID` | Delete an expense by its id |
| `budget set CATEGORY AMOUNT` | Create or update a monthly category budget |
| `budget list` | Show budgets next to this month's spending |
| `budget remove CATEGORY` | Remove a budget |
| `summary [--month YYYY-MM]` | Show category totals and remaining budget |
| `export [--month YYYY-MM] [-o FILE]` | Write a month of expenses to CSV |
| `categories` | Show every category, its count, total, and budget |

Global option: `--db PATH` selects the SQLite file (default `expenses.db`, or the
`EXPENSE_TRACKER_DB` environment variable). It must come before the command:
`python3 main.py --db school.db list`.

## Example session

```text
$ python3 main.py add 12.50 food -d "Campus lunch" --date 2026-12-10
Added expense #1: $12.50 for food on 2026-12-10

$ python3 main.py add 40 transport -d "Monthly bus pass" --date 2026-12-01
Added expense #2: $40.00 for transport on 2026-12-01

$ python3 main.py add 22.30 food -d "Groceries" --date 2026-12-03
Added expense #3: $22.30 for food on 2026-12-03

$ python3 main.py budget set food 150
Budget for food set to $150.00 per month.

$ python3 main.py summary --month 2026-12
December 2026 (2026-12)
3 expense(s) | total $74.80 | budgets $150.00

Category    Spent   Budget  Remaining
---------  ------  -------  ---------
transport  $40.00        -          -
food       $34.80  $150.00    $115.20

$ python3 main.py export --month 2026-12 -o december.csv
Exported 3 expense(s) for 2026-12 to /home/you/expense-tracker-cli/december.csv
Total exported: $74.80

$ cat december.csv
date,category,description,amount
2026-12-01,transport,Monthly bus pass,40.00
2026-12-03,food,Groceries,22.30
2026-12-10,food,Campus lunch,12.50
```

If a category has a budget, adding an expense that pushes it over the limit prints
a warning:

```text
$ python3 main.py add 120.00 food
Added expense #4: $120.00 for food on 2026-12-10
warning: food is $4.80 over its $150.00 monthly budget.
```

## How it works

**Money is stored in cents.** `$12.50` becomes `1250`, so totals never drift the
way floating-point dollars can. `utils.parse_amount_to_cents` validates input and
`utils.format_money` prints it back with a `$` and thousands separators.

**Schema** (`expense_tracker/database.py`):

```sql
expenses(id, amount_cents, category, description, spent_on, created_at)
budgets (category, amount_cents, updated_at)
```

Dates are stored as ISO `YYYY-MM-DD` text, so a month filter is simply
`substr(spent_on, 1, 7) = '2026-12'`. Every query in `storage.py` uses `?`
placeholders, never string concatenation, which keeps user input out of the SQL.

**Layout:**

```text
expense-tracker-cli/
├── expense_tracker/
│   ├── __init__.py
│   ├── __main__.py     # enables python -m expense_tracker
│   ├── cli.py          # argparse commands and console output
│   ├── database.py     # connection + schema creation
│   ├── storage.py      # all SQL reads and writes
│   ├── reports.py      # monthly summary, tables, CSV export
│   └── utils.py        # parsing, validation, money formatting
├── tests/
│   ├── test_cli.py     # end-to-end command tests
│   ├── test_storage.py # database behavior
│   ├── test_reports.py # summaries and CSV output
│   └── test_utils.py   # input parsing and formatting
├── main.py             # run without installing
├── pyproject.toml
└── README.md
```

Budgets are per category and apply to every month, so you can compare this month's
spending against the same limit next month.

## Running the tests

```bash
python3 -m unittest discover -v
```

The CLI tests call `cli.main([...])` directly with `--db` pointing at a temporary
database, and capture printed output instead of spawning subprocesses.

## Exercises

1. Add an `edit ID` command that updates amount, category, date, or note.
2. Add `summary --year YYYY` that aggregates all twelve months.
3. Make budgets month-specific by adding a `month` column to `budgets`.
4. Add a `--json` flag that prints summaries as JSON for scripting.
5. Sort the summary by budget usage percentage instead of amount spent.
