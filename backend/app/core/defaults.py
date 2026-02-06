"""
Default scoring configuration for the Property Scoring Tool.

This defines the default values for all scoring parameters.
Users can customize these via presets stored in SQLite.
"""

from typing import Any, Dict

DEFAULT_CONFIG: Dict[str, Any] = {
    # ===========================================
    # SCORING WEIGHTS (Total: 100 points)
    # Ownership: 50%, Value: 20%, Location: 17%, Urgency: 13%
    # ===========================================

    # Urgency tiers (13 pts max) - Same for AUCTION and PREFORECLOSURE
    "urgency_tiers": {
        "foreclosure": [
            {"max_days": 14, "points": 13},
            {"max_days": 30, "points": 10},
            {"max_days": 60, "points": 7},
            {"max_days": 120, "points": 4},
            {"max_days": 999999, "points": 2},
        ],
        "foreclosure_past": 2,  # Points for past auction dates (redemption period)
        # Preforeclosure uses same tiers as foreclosure now
        "preforeclosure": [
            {"max_days": 14, "points": 13},
            {"max_days": 30, "points": 10},
            {"max_days": 60, "points": 7},
            {"max_days": 120, "points": 4},
            {"max_days": 999999, "points": 2},
        ],
        "preforeclosure_no_date": 2,  # Points when no date available
    },
    # Ownership duration tiers (50 pts max) - THIS IS NOW THE BIGGEST FACTOR
    "ownership_tiers": [
        {"min_years": 20, "points": 50},
        {"min_years": 15, "points": 40},
        {"min_years": 10, "points": 30},
        {"min_years": 5, "points": 15},
        {"min_years": 0, "points": 0},
    ],
    # Value bands for scoring (20 pts max)
    "value_bands": [
        {"min": 150000, "max": 250000, "points": 20},  # Sweet spot
        {"min": 100000, "max": 149999, "points": 16},  # Good lower range
        {"min": 250001, "max": 300000, "points": 12},  # Good upper range
        {"min": 50000, "max": 99999, "points": 6},     # Lower value
        {"min": 300001, "max": 350000, "points": 4},   # Getting expensive
    ],
    # Penalty removed - value bands handle this (outside range = 0 pts)
    "penalty": {"threshold": 999999999, "points": 0},
    # City to Territory Priority mapping (OKC metro area)
    "territory_priorities": {
        "oklahoma city": {
            "default": 3,  # NW OKC default
            "ne": 16,      # NE OKC deprioritized
            "sw": 1,       # SW OKC top priority
            "s": 1,        # S direction treated as SW
        },
        # Core OKC suburbs (high priority)
        "moore": 2,
        "midwest city": 4,
        "del city": 5,
        "yukon": 9,
        "bethany": 9,
        "warr acres": 9,
        "the village": 6,
        "village": 6,  # Alternative name for The Village
        "nichols hills": 6,
        # Inner ring suburbs
        "newalla": 6,
        "choctaw": 7,
        "harrah": 7,
        "jones": 7,
        "luther": 8,
        "edmond": 8,
        "mustang": 9,
        "norman": 10,
        "el reno": 11,
        "noble": 12,
        # Outer suburbs
        "shawnee": 13,
        "mcloud": 13,
        "mccloud": 13,  # Alternative spelling
        "tecumseh": 13,
        "spencer": 14,
        "piedmont": 14,
        "guthrie": 14,
        "newcastle": 14,
        "blanchard": 14,
        "tuttle": 14,
        # Further out but still in territory
        "purcell": 15,
        "lexington": 15,
        "slaughterville": 15,
        "sperry": 15,
    },
    "default_territory_priority": 16,  # Unknown cities
    # Territory Priority to Location Points mapping (17 pts max)
    "location_points": {
        1: 17,   # SW OKC
        2: 15,   # Moore
        3: 13,   # NW OKC
        4: 10,   # Midwest City
        5: 10,   # Del City
        6: 7,    # The Village, Nichols Hills, Newalla
        7: 7,    # Choctaw, Harrah, Jones
        8: 7,    # Luther, Edmond
        9: 7,    # Mustang, Yukon, Bethany, Warr Acres
        10: 7,   # Norman
        11: 4,   # El Reno
        12: 4,   # Noble
        13: 4,   # Shawnee, Mcloud, Tecumseh
        14: 4,   # Spencer, Piedmont, Guthrie, Newcastle, Blanchard, Tuttle
        15: 0,   # Purcell, Lexington, Slaughterville, Sperry
        16: 0,   # Unknown/Other
    },
    # Recommended driving routes - maps route name to list of city names (lowercased)
    # OKC directions use special keys: "oklahoma city:sw", "oklahoma city:nw", "oklahoma city:ne"
    "routes": {
        "Route 1: South Metro": [
            "oklahoma city:sw", "moore", "norman", "del city", "midwest city",
            "collinsville", "newalla", "purcell", "washington", "choctaw", "noble",
        ],
        "Route 2: North Metro": [
            "oklahoma city:nw", "nichols hills", "the village", "village",
        ],
        "Route 3: Edmond Area": [
            "edmond", "luther", "guthrie",
        ],
        "Route 4: Northeast Metro": [
            "oklahoma city:ne", "spencer", "jones",
        ],
        "Route 5: West Metro": [
            "bethany", "yukon", "el reno", "mustang", "warr acres", "piedmont",
        ],
    },
}


def get_default_config() -> Dict[str, Any]:
    """Return a copy of the default configuration."""
    import copy
    return copy.deepcopy(DEFAULT_CONFIG)
