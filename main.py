"""Run the expense tracker without installing it: python main.py <command>"""

import sys

from expense_tracker.cli import main

if __name__ == "__main__":
    sys.exit(main())
