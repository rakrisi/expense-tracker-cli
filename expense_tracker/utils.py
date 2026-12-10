"""Input parsing, validation, and money formatting helpers."""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation

MONTH_PATTERN = re.compile(r"^\d{4}-\d{2}$")


class ValidationError(ValueError):
    """Raised when user input cannot be accepted."""


def parse_amount_to_cents(text: str) -> int:
    """Turn user input like '12.50', '1,200', or '$4' into integer cents."""
    cleaned = text.strip().replace(",", "")
    if cleaned.startswith("$"):
        cleaned = cleaned[1:].strip()
    if not cleaned:
        raise ValidationError("Amount is required, for example 12.50.")

    try:
        value = Decimal(cleaned)
    except InvalidOperation:
        raise ValidationError(f"'{text}' is not a valid amount. Try 12.50.") from None

    if not value.is_finite() or value <= 0:
        raise ValidationError("Amount must be greater than zero.")

    cents = value * 100
    if cents != cents.to_integral_value():
        raise ValidationError("Amount can have at most two decimal places.")
    return int(cents)


def format_money(cents: int) -> str:
    """Format integer cents as '$1,234.56' (negative values become '-$5.00')."""
    sign = "-" if cents < 0 else ""
    dollars, remainder = divmod(abs(cents), 100)
    return f"{sign}${dollars:,}.{remainder:02d}"


def format_amount(cents: int) -> str:
    """Format integer cents for CSV output, without a currency symbol."""
    sign = "-" if cents < 0 else ""
    dollars, remainder = divmod(abs(cents), 100)
    return f"{sign}{dollars}.{remainder:02d}"


def parse_date(text: str) -> str:
    """Validate a YYYY-MM-DD date and return it in ISO form."""
    try:
        return date.fromisoformat(text.strip()).isoformat()
    except (ValueError, TypeError):
        raise ValidationError(
            "Date must be in YYYY-MM-DD format, for example 2026-12-10."
        ) from None


def parse_month(text: str) -> str:
    """Validate a YYYY-MM month string."""
    cleaned = text.strip()
    if not MONTH_PATTERN.match(cleaned):
        raise ValidationError(
            "Month must be in YYYY-MM format, for example 2026-12."
        )
    try:
        date.fromisoformat(cleaned + "-01")
    except ValueError:
        raise ValidationError(f"'{cleaned}' is not a real month.") from None
    return cleaned


def month_label(month: str) -> str:
    """Return a friendly label such as 'December 2026'."""
    return date.fromisoformat(month + "-01").strftime("%B %Y")


def current_month() -> str:
    return date.today().strftime("%Y-%m")


def today_iso() -> str:
    return date.today().isoformat()


def normalize_category(text: str) -> str:
    """Lowercase a category and collapse repeated whitespace."""
    cleaned = " ".join(text.lower().split())
    if not cleaned:
        raise ValidationError("Category cannot be empty.")
    return cleaned
