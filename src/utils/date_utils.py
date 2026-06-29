"""
utils/date_utils.py
Date calculation utilities.
Weekend days (Sat/Sun) are excluded from leave count.
All dates stored as ISO strings: YYYY-MM-DD.
"""

from datetime import date, timedelta


def parse_date(date_str: str) -> date:
    """Parse YYYY-MM-DD string to date object."""
    try:
        return date.fromisoformat(date_str)
    except ValueError:
        raise ValueError(f"Invalid date format '{date_str}'. Expected YYYY-MM-DD.")


def count_working_days(start: date, end: date) -> int:
    """Count Mon–Fri working days between start and end (inclusive)."""
    if start > end:
        return 0
    count = 0
    current = start
    while current <= end:
        if current.weekday() < 5:   # 0=Mon … 4=Fri
            count += 1
        current += timedelta(days=1)
    return count


def validate_date_range(start_str: str, end_str: str) -> tuple[date, date, int]:
    """
    Parse, validate, and count working days.
    Returns (start_date, end_date, working_days).
    Raises InvalidDateRangeError on bad input.
    """
    from src.models.exceptions import InvalidDateRangeError

    start = parse_date(start_str)
    end   = parse_date(end_str)

    if start < date.today():
        raise InvalidDateRangeError("Start date cannot be in the past.")
    if end < start:
        raise InvalidDateRangeError("End date must be on or after start date.")

    days = count_working_days(start, end)
    if days == 0:
        raise InvalidDateRangeError(
            "Selected date range falls entirely on weekends. "
            "Please choose working days."
        )
    return start, end, days


def get_year(date_str: str) -> int:
    return parse_date(date_str).year
