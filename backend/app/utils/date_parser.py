"""
Date parsing utilities for the Property Scoring Tool.

Handles various date formats commonly found in property lead CSVs.
"""

from datetime import date, datetime
from typing import Any, Optional, Union

import pandas as pd

# Common date formats to try
DATE_FORMATS = [
    "%Y-%m-%d",          # 2024-01-15
    "%m/%d/%Y",          # 01/15/2024
    "%m-%d-%Y",          # 01-15-2024
    "%m/%d/%y",          # 01/15/24
    "%m-%d-%y",          # 01-15-24
    "%d/%m/%Y",          # 15/01/2024
    "%d-%m-%Y",          # 15-01-2024
    "%Y/%m/%d",          # 2024/01/15
    "%B %d, %Y",         # January 15, 2024
    "%b %d, %Y",         # Jan 15, 2024
    "%d %B %Y",          # 15 January 2024
    "%d %b %Y",          # 15 Jan 2024
]


def parse_date(value: Any) -> Optional[date]:
    """
    Parse a date from various formats.

    Args:
        value: Date value (string, datetime, date, or None)

    Returns:
        date object or None if parsing fails
    """
    if value is None or pd.isna(value):
        return None

    # Already a date
    if isinstance(value, date) and not isinstance(value, datetime):
        return value

    # Datetime - extract date
    if isinstance(value, datetime):
        return value.date()

    # Try parsing as string
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return None

        # Try each format
        for fmt in DATE_FORMATS:
            try:
                return datetime.strptime(value, fmt).date()
            except ValueError:
                continue

        # Try pandas parsing as fallback, but only for strings that look
        # like they contain a full date (have at least a year component).
        # This prevents ambiguous strings like "6/30" from being parsed
        # as June 30 of the current year.
        import re
        if re.search(r'\d{4}|\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}', value):
            try:
                parsed = pd.to_datetime(value, errors="coerce")
                if pd.notna(parsed):
                    return parsed.date()
            except Exception:
                pass

    return None


def normalize_date_column(series: pd.Series) -> pd.Series:
    """
    Normalize an entire column of dates.

    Args:
        series: Pandas Series with date values

    Returns:
        Series with normalized date objects
    """
    return series.apply(parse_date)


def format_date(d: Optional[date], fmt: str = "%Y-%m-%d") -> Optional[str]:
    """
    Format a date for output.

    Args:
        d: date object or None
        fmt: Output format string

    Returns:
        Formatted date string or None
    """
    if d is None:
        return None
    return d.strftime(fmt)


def parse_auction_date_from_tag(tag_value: Any) -> Optional[date]:
    """
    Parse auction date from RESimpli TagId field.

    If multiple auction dates exist, returns the MOST RECENT (latest) date.

    TagId format examples:
    - "Auction 01/26,Auction date : 1/21/2026" -> Jan 21, 2026
    - "Auction 02/26,Auction date: 2/3/2026" -> Feb 3, 2026
    - "Auction 10/25,Auction 02/26,Auction Date: 2/17/2026" -> Feb 17, 2026 (latest)
    - "Auction 01/26" -> Jan 2026 (use 1st of month)

    Date interpretation:
    - M/D/YYYY or M/D/YY -> Full date (month/day/year)
    - M/YY -> Month/Year only (assume 1st of month) - e.g., 1/26 = Jan 2026

    Args:
        tag_value: TagId string value

    Returns:
        Most recent parsed auction date or None
    """
    import re

    if tag_value is None or pd.isna(tag_value):
        return None

    tag_str = str(tag_value)
    all_dates = []

    # Find ALL full date patterns: "Auction date : M/D/YYYY" or "Auction Date: M/D/YY"
    full_date_pattern = r"auction\s*date\s*:?\s*(\d{1,2})/(\d{1,2})/(\d{2,4})"
    for match in re.finditer(full_date_pattern, tag_str, re.IGNORECASE):
        month, day, year = match.groups()
        month, day = int(month), int(day)
        year = int(year)
        # Handle 2-digit year
        if year < 100:
            year = 2000 + year
        try:
            all_dates.append(date(year, month, day))
        except ValueError:
            continue

    # Find ALL month/year only patterns: "Auction M/YY" (e.g., "Auction 01/26" = Jan 2026)
    month_year_pattern = r"auction\s+(\d{1,2})/(\d{2})(?:\s|,|$)"
    for match in re.finditer(month_year_pattern, tag_str, re.IGNORECASE):
        month, year = match.groups()
        month = int(month)
        year = 2000 + int(year)
        try:
            # Use first day of month
            all_dates.append(date(year, month, 1))
        except ValueError:
            continue

    # Return the most recent (latest) date
    if all_dates:
        return max(all_dates)

    return None


def parse_ownership_duration(duration_value: Any) -> Optional[float]:
    """
    Parse ownership duration from RESimpli format.

    Duration format examples:
    - "32 Month"
    - "113 Month"
    - "247 Month"

    Args:
        duration_value: Ownership duration string

    Returns:
        Years of ownership (float) or None
    """
    import re

    if duration_value is None or pd.isna(duration_value):
        return None

    duration_str = str(duration_value).strip()

    # Already a number
    try:
        return float(duration_str)
    except ValueError:
        pass

    # Parse "X Month" format
    match = re.search(r"(\d+)\s*[Mm]onth", duration_str)
    if match:
        months = int(match.group(1))
        return months / 12.0

    # Parse "X Year" format
    match = re.search(r"(\d+)\s*[Yy]ear", duration_str)
    if match:
        return float(match.group(1))

    return None


def format_date_short(d: Optional[date]) -> str:
    """
    Format date as short M/D format for Road Warrior name field.

    Args:
        d: date object or None

    Returns:
        Short date string like "1/21" or empty string
    """
    if d is None:
        return ""
    return f"{d.month}/{d.day}"
