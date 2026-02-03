"""
Territory assignment logic for the Property Scoring Tool.

Assigns Territory_Priority based on city and address direction indicators.
"""

import re
from typing import Any, Optional

from .defaults import DEFAULT_CONFIG


def has_standalone_s(address: str) -> bool:
    """
    Check if address contains standalone 'S' token.

    Matches 'S' as a whole word (e.g., '123 S Main St'),
    but not 'S.' abbreviations or words containing S like 'South'.

    Args:
        address: Street address string

    Returns:
        True if standalone 'S' found, False otherwise
    """
    # Match 'S' as whole word, not followed by a period
    # \bS\b matches word boundary + S + word boundary
    # (?!\.) negative lookahead ensures not followed by period
    return bool(re.search(r"\bS\b(?!\.)", address.upper()))


def assign_territory(
    city: str,
    address: str,
    config: Optional[dict] = None
) -> int:
    """
    Assign Territory_Priority based on city and address.

    Logic:
    - Oklahoma City: Check address for direction indicators
      - NE in address => 16 (deprioritized)
      - SW in address OR standalone S token => 1 (top priority)
      - Default (including SE) => 3 (NW OKC)
    - Other cities: Direct mapping from config
    - Unknown cities: 16 (lowest priority)

    Args:
        city: City name
        address: Street address
        config: Optional scoring config (uses defaults if not provided)

    Returns:
        Territory priority (1-16, lower is higher priority)
    """
    if config is None:
        config = DEFAULT_CONFIG

    city_lower = city.strip().lower() if city else ""
    addr_upper = address.upper() if address else ""

    territory_config = config.get("territory_priorities", {})
    default_priority = config.get("default_territory_priority", 16)

    # Handle Oklahoma City with direction-based logic
    if city_lower == "oklahoma city":
        okc_config = territory_config.get("oklahoma city", {})

        # Check for NE direction (deprioritized)
        if "NE" in addr_upper:
            return okc_config.get("ne", 16)

        # Check for SW direction OR standalone S (top priority)
        if "SW" in addr_upper or has_standalone_s(address):
            return okc_config.get("sw", 1)

        # Default to NW OKC (includes SE and no direction)
        return okc_config.get("default", 3)

    # Look up city in territory priorities
    if city_lower in territory_config:
        priority = territory_config[city_lower]
        # If it's a dict (like OKC), return default priority
        if isinstance(priority, dict):
            return priority.get("default", default_priority)
        return priority

    # Unknown city
    return default_priority


def get_location_points(
    territory_priority: int,
    config: Optional[dict] = None
) -> int:
    """
    Get Location_Pts based on Territory_Priority.

    Args:
        territory_priority: The territory priority (1-16)
        config: Optional scoring config (uses defaults if not provided)

    Returns:
        Location points (0-10)
    """
    if config is None:
        config = DEFAULT_CONFIG

    location_points = config.get("location_points", {})
    return location_points.get(territory_priority, 0)
