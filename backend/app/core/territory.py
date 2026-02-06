"""
Territory assignment logic for the Property Scoring Tool.

Assigns Territory_Priority based on city and address direction indicators.
Uses zip code as fallback for OKC addresses without direction signals.
"""

import re
from typing import Any, Optional

from .defaults import DEFAULT_CONFIG

# OKC zip code to quadrant mapping
# Used as fallback when the street address has no direction indicator (N/S/E/W/NE/NW/SW/SE)
# Built from geographic analysis of OKC zip code boundaries
OKC_ZIP_QUADRANT = {
    # NW OKC zips
    73099: "nw", 73103: "nw", 73106: "nw", 73107: "nw", 73112: "nw",
    73114: "nw", 73116: "nw", 73118: "nw", 73120: "nw", 73122: "nw",
    73127: "nw", 73132: "nw", 73142: "nw", 73162: "nw",
    # SW OKC zips
    73108: "sw", 73109: "sw", 73119: "sw", 73128: "sw", 73139: "sw",
    73159: "sw", 73169: "sw", 73170: "sw", 73173: "sw", 73179: "sw",
    # NE OKC zips
    73105: "ne", 73111: "ne", 73117: "ne", 73121: "ne", 73130: "ne",
    73131: "ne", 73141: "ne", 73151: "ne",
    # SE OKC zips
    73110: "se", 73129: "se", 73135: "se", 73145: "se", 73149: "se",
    73150: "se", 73160: "se", 73165: "se",
}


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


def _get_okc_direction_from_address(address: str) -> Optional[str]:
    """
    Detect OKC quadrant direction from street address.

    Uses word-boundary matching to avoid false positives from words
    like "Hefner" (contains NE), "Diane" (contains NE), "Pinewood" (contains NE),
    "Westfield" (contains W), etc.

    Direction must appear as a standalone word, typically after the house number:
    e.g. "1234 NE 50th St", "5678 SW 29th St", "910 N Barnes Ave"

    Returns:
        'ne', 'sw', 'nw', 'se', 's', 'n', or None if no direction found
    """
    addr_upper = address.upper() if address else ""
    if not addr_upper:
        return None

    # Match direction as standalone word (word boundaries on both sides)
    # (?!\.) prevents matching abbreviations like "N.E."
    if re.search(r"\bNE\b", addr_upper):
        return "ne"
    if re.search(r"\bSW\b", addr_upper) or has_standalone_s(address):
        return "sw"
    if re.search(r"\bNW\b", addr_upper):
        return "nw"
    if re.search(r"\bSE\b", addr_upper):
        return "se"

    # Check for standalone N, E, W (less common but possible)
    if re.search(r"\bN\b(?!\.)", addr_upper):
        return "nw"  # N addresses treated as NW
    if re.search(r"\bW\b(?!\.)", addr_upper):
        return "nw"  # W addresses treated as NW
    if re.search(r"\bE\b(?!\.)", addr_upper):
        return "ne"  # E addresses treated as NE

    return None


def _get_okc_direction_from_zip(zip_code: Any) -> Optional[str]:
    """
    Look up OKC quadrant from zip code.

    Args:
        zip_code: Zip code (string or number)

    Returns:
        'ne', 'sw', 'nw', 'se', or None if zip not in OKC map
    """
    if zip_code is None:
        return None
    try:
        z = int(float(str(zip_code).strip().split("-")[0]))  # Handle "73109-1234" format
        return OKC_ZIP_QUADRANT.get(z)
    except (ValueError, TypeError):
        return None


def assign_territory(
    city: str,
    address: str,
    config: Optional[dict] = None,
    zip_code: Any = None
) -> int:
    """
    Assign Territory_Priority based on city, address, and zip code.

    Logic:
    - Oklahoma City: Check address for direction indicators first,
      then fall back to zip code if no direction found
      - NE => 16 (deprioritized)
      - SW or S => 1 (top priority)
      - SE => treated as SW (priority 1)
      - NW or no direction => 3 (NW OKC)
    - Other cities: Direct mapping from config
    - Unknown cities: 16 (lowest priority)

    Args:
        city: City name
        address: Street address
        config: Optional scoring config (uses defaults if not provided)
        zip_code: Optional zip code for OKC quadrant fallback

    Returns:
        Territory priority (1-16, lower is higher priority)
    """
    if config is None:
        config = DEFAULT_CONFIG

    city_lower = city.strip().lower() if city else ""

    territory_config = config.get("territory_priorities", {})
    default_priority = config.get("default_territory_priority", 16)

    # Handle Oklahoma City with direction-based logic
    if city_lower == "oklahoma city":
        okc_config = territory_config.get("oklahoma city", {})

        # Try address direction first, then zip code fallback
        direction = _get_okc_direction_from_address(address)
        if direction is None:
            direction = _get_okc_direction_from_zip(zip_code)

        if direction == "ne":
            return okc_config.get("ne", 16)
        elif direction in ("sw", "se", "s"):
            # SW, SE, and S all go to SW priority
            return okc_config.get("sw", 1)
        else:
            # NW, N, W, or still unknown -> NW OKC default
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
