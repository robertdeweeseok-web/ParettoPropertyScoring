"""
Scoring engine for the Property Scoring Tool.

Pure functions for computing Knock Scores based on property data.
All scoring is deterministic - no LLM involvement.
"""

from datetime import date, datetime
from typing import Any, Optional, Union

import pandas as pd

from .defaults import DEFAULT_CONFIG
from .territory import assign_territory, get_location_points


def classify_lead_type(row: pd.Series) -> str:
    """
    Classify the lead type based on list_id column or dates.

    Priority:
    1. If list_id contains "auction" (case-insensitive) => AUCTION
    2. If list_id contains "preforeclosure" or "foreclosure" => PREFORECLOSURE
    3. If list_id contains "probate" => PROBATE
    4. Fall back to date-based detection
    5. Everything else => OTHER (Equity, etc.)

    Args:
        row: DataFrame row with list_id, auction_date, preforeclosure_date

    Returns:
        'AUCTION', 'PREFORECLOSURE', 'PROBATE', or 'OTHER'
    """
    # First check list_id column (from RESimpli's ListId)
    list_id = row.get("list_id", "")
    if list_id and pd.notna(list_id):
        list_id_lower = str(list_id).lower().strip()

        if "auction" in list_id_lower:
            return "AUCTION"
        elif "preforeclosure" in list_id_lower or "foreclosure" in list_id_lower:
            return "PREFORECLOSURE"
        elif "probate" in list_id_lower:
            return "PROBATE"

    # Fall back to date-based detection
    if pd.notna(row.get("auction_date")):
        return "AUCTION"
    elif pd.notna(row.get("preforeclosure_date")):
        return "PREFORECLOSURE"

    # Everything else (Equity, unknown)
    return "OTHER"


def calculate_days_to_auction(
    auction_date: Union[date, datetime, None],
    reference_date: Optional[date] = None
) -> Optional[int]:
    """
    Calculate days until auction.

    Args:
        auction_date: The auction date
        reference_date: Reference date (defaults to today)

    Returns:
        Number of days to auction (negative if past), or None if no date
    """
    if auction_date is None or pd.isna(auction_date):
        return None

    if reference_date is None:
        reference_date = date.today()

    if isinstance(auction_date, datetime):
        auction_date = auction_date.date()
    if isinstance(reference_date, datetime):
        reference_date = reference_date.date()

    return (auction_date - reference_date).days


def calculate_days_since_preforeclosure(
    preforeclosure_date: Union[date, datetime, None],
    list_added_date: Union[date, datetime, None],
    reference_date: Optional[date] = None
) -> Optional[int]:
    """
    Calculate days since preforeclosure/listing date.

    Uses preforeclosure_date if available, falls back to list_added_date.

    Args:
        preforeclosure_date: The preforeclosure date
        list_added_date: Fallback date (when lead was added)
        reference_date: Reference date (defaults to today)

    Returns:
        Number of days since date, or None if no date available
    """
    if reference_date is None:
        reference_date = date.today()

    if isinstance(reference_date, datetime):
        reference_date = reference_date.date()

    # Try preforeclosure_date first
    use_date = None
    if preforeclosure_date is not None and not pd.isna(preforeclosure_date):
        use_date = preforeclosure_date
    elif list_added_date is not None and not pd.isna(list_added_date):
        use_date = list_added_date

    if use_date is None:
        return None

    if isinstance(use_date, datetime):
        use_date = use_date.date()

    return (reference_date - use_date).days


def calculate_urgency_points(
    lead_type: str,
    days_to_auction: Optional[int],
    days_since_preforeclosure: Optional[int],
    config: Optional[dict] = None
) -> int:
    """
    Calculate Urgency_Pts based on lead type and timing.

    Args:
        lead_type: 'AUCTION', 'PREFORECLOSURE', or 'OTHER'
        days_to_auction: Days until auction (for auctions)
        days_since_preforeclosure: Days since preforeclosure date
        config: Optional scoring config

    Returns:
        Urgency points (0-70)
    """
    if config is None:
        config = DEFAULT_CONFIG

    urgency_config = config.get("urgency_tiers", {})

    if lead_type == "AUCTION":
        if days_to_auction is None:
            return 0

        # Past auction dates (redemption period)
        if days_to_auction < 0:
            return urgency_config.get("foreclosure_past", 15)

        # Find matching tier (uses "foreclosure" key for auction tiers)
        tiers = urgency_config.get("foreclosure", [])
        for tier in tiers:
            if days_to_auction <= tier["max_days"]:
                return tier["points"]
        return 10  # Default

    elif lead_type == "PREFORECLOSURE":
        if days_since_preforeclosure is None:
            return urgency_config.get("preforeclosure_no_date", 10)

        # Find matching tier (lower days = fresher = higher score)
        tiers = urgency_config.get("preforeclosure", [])
        for tier in tiers:
            if days_since_preforeclosure <= tier["max_days"]:
                return tier["points"]
        return 10  # Default

    else:  # OTHER (Probate, Equity, etc.)
        return 0


def calculate_ownership_points(
    ownership_years: Optional[float],
    config: Optional[dict] = None
) -> int:
    """
    Calculate Ownership_Pts based on years of ownership.

    Args:
        ownership_years: Number of years owned
        config: Optional scoring config

    Returns:
        Ownership points (0-20)
    """
    if config is None:
        config = DEFAULT_CONFIG

    if ownership_years is None or pd.isna(ownership_years):
        return 0

    tiers = config.get("ownership_tiers", [])
    for tier in tiers:
        if ownership_years >= tier["min_years"]:
            return tier["points"]
    return 0


def calculate_value_points(
    value: Optional[float],
    config: Optional[dict] = None
) -> int:
    """
    Calculate Value_Pts based on property value/ARV.

    Args:
        value: Property value or ARV
        config: Optional scoring config

    Returns:
        Value points (0-14)
    """
    if config is None:
        config = DEFAULT_CONFIG

    if value is None or pd.isna(value):
        return 0

    bands = config.get("value_bands", [])
    for band in bands:
        if band["min"] <= value <= band["max"]:
            return band["points"]
    return 0


def calculate_penalty_points(
    value: Optional[float],
    config: Optional[dict] = None
) -> int:
    """
    Calculate Penalty_Pts for high-value properties.

    Args:
        value: Property value or ARV
        config: Optional scoring config

    Returns:
        Penalty points (negative or 0)
    """
    if config is None:
        config = DEFAULT_CONFIG

    if value is None or pd.isna(value):
        return 0

    penalty_config = config.get("penalty", {})
    threshold = penalty_config.get("threshold", 350000)
    penalty = penalty_config.get("points", -25)

    if value > threshold:
        return penalty
    return 0


def score_row(
    row: pd.Series,
    config: Optional[dict] = None,
    reference_date: Optional[date] = None
) -> dict:
    """
    Score a single property lead.

    Args:
        row: DataFrame row with property data
        config: Optional scoring config
        reference_date: Reference date for time calculations

    Returns:
        Dict with all computed scoring fields
    """
    if config is None:
        config = DEFAULT_CONFIG

    # Territory assignment
    city = row.get("city", "")
    address = row.get("address", "")
    zip_code = row.get("zip_code", None)
    territory_priority = assign_territory(city, address, config, zip_code=zip_code)
    location_pts = get_location_points(territory_priority, config)

    # Lead type classification
    lead_type = classify_lead_type(row)

    # Time-based calculations
    days_to_auction = calculate_days_to_auction(
        row.get("auction_date"),
        reference_date
    )
    days_since_preforeclosure = calculate_days_since_preforeclosure(
        row.get("preforeclosure_date"),
        row.get("list_added_date"),
        reference_date
    )

    # Score components
    urgency_pts = calculate_urgency_points(
        lead_type, days_to_auction, days_since_preforeclosure, config
    )
    ownership_pts = calculate_ownership_points(
        row.get("ownership_years"), config
    )
    value = row.get("value_or_arv")
    value_pts = calculate_value_points(value, config)
    penalty_pts = calculate_penalty_points(value, config)

    # Total Knock Score
    knock_score = (
        urgency_pts + ownership_pts + location_pts + value_pts + penalty_pts
    )

    return {
        "Territory_Priority": territory_priority,
        "Lead_Type": lead_type,
        "Days_To_Auction": days_to_auction,
        "Days_Since_Preforeclosure": days_since_preforeclosure,
        "Urgency_Pts": urgency_pts,
        "Ownership_Pts": ownership_pts,
        "Location_Pts": location_pts,
        "Value_Pts": value_pts,
        "Penalty_Pts": penalty_pts,
        "Knock_Score": knock_score,
    }


def score(
    df: pd.DataFrame,
    config: Optional[dict] = None,
    reference_date: Optional[date] = None
) -> pd.DataFrame:
    """
    Score all property leads in a DataFrame.

    This is the main entry point for scoring. It's a pure function that
    takes a DataFrame and config and returns a new DataFrame with all
    scoring columns added.

    Args:
        df: DataFrame with property data (must have canonical column names)
        config: Optional scoring config (uses defaults if not provided)
        reference_date: Reference date for time calculations (defaults to today)

    Returns:
        New DataFrame with original columns plus scoring columns, sorted by
        Territory_Priority (ascending) then Knock_Score (descending)
    """
    if config is None:
        config = DEFAULT_CONFIG

    if reference_date is None:
        reference_date = date.today()

    # Create a copy to avoid modifying the original
    result_df = df.copy()

    # Handle empty DataFrame
    if len(result_df) == 0:
        # Add empty scoring columns
        for col in ["Territory_Priority", "Lead_Type", "Days_To_Auction",
                    "Days_Since_Preforeclosure", "Urgency_Pts", "Ownership_Pts",
                    "Location_Pts", "Value_Pts", "Penalty_Pts", "Knock_Score"]:
            result_df[col] = pd.Series(dtype='object')
        return result_df

    # Score each row
    scoring_results = result_df.apply(
        lambda row: score_row(row, config, reference_date),
        axis=1
    )

    # Convert to DataFrame and join
    scoring_df = pd.DataFrame(scoring_results.tolist())

    # Add scoring columns to result
    for col in scoring_df.columns:
        result_df[col] = scoring_df[col]

    # Sort by Territory_Priority (ascending) then Knock_Score (descending)
    # Using stable sort to maintain original order for ties
    result_df = result_df.sort_values(
        by=["Territory_Priority", "Knock_Score"],
        ascending=[True, False],
        kind="stable"
    ).reset_index(drop=True)

    # Normalize Knock_Score to 0-100 range
    # Best lead = 100, worst lead = 0
    raw_scores = result_df["Knock_Score"]
    min_score = raw_scores.min()
    max_score = raw_scores.max()

    if max_score > min_score:
        # Normalize: (score - min) / (max - min) * 100
        result_df["Knock_Score"] = ((raw_scores - min_score) / (max_score - min_score) * 100).round().astype(int)
    elif len(result_df) == 1:
        # Single row - give it 100
        result_df["Knock_Score"] = 100
    else:
        # All same score - give them all 100
        result_df["Knock_Score"] = 100

    return result_df


def get_summary_stats(df: pd.DataFrame) -> dict:
    """
    Calculate summary statistics for scored leads.

    Args:
        df: Scored DataFrame (must have scoring columns)

    Returns:
        Dict with summary statistics
    """
    total_rows = len(df)

    # Count by lead type
    lead_type_counts = df["Lead_Type"].value_counts().to_dict()

    # Knock Score statistics
    knock_scores = df["Knock_Score"]
    score_stats = {
        "min": int(knock_scores.min()) if total_rows > 0 else 0,
        "median": int(knock_scores.median()) if total_rows > 0 else 0,
        "max": int(knock_scores.max()) if total_rows > 0 else 0,
    }

    # Top 10 territories by count
    territory_counts = (
        df.groupby("Territory_Priority")
        .size()
        .sort_values(ascending=False)
        .head(10)
        .to_dict()
    )

    # Collect actual city names per territory from the data
    # For Oklahoma City, append direction (SW/NW/NE) to distinguish territories
    territory_cities: dict = {}
    if "city" in df.columns:
        for priority, group in df.groupby("Territory_Priority"):
            cities = set()
            for _, row in group.iterrows():
                city = str(row.get("city", "")).strip().title()
                if not city:
                    continue
                if city.lower() == "oklahoma city" and "address" in df.columns:
                    addr = str(row.get("address", "")).upper()
                    if int(priority) == 1:
                        cities.add("SW Oklahoma City")
                    elif int(priority) == 16 and "NE" in addr:
                        cities.add("NE Oklahoma City")
                    elif int(priority) == 3:
                        cities.add("NW Oklahoma City")
                    else:
                        cities.add(city)
                else:
                    cities.add(city)
            territory_cities[int(priority)] = sorted(c for c in cities if c)

    return {
        "total_rows": total_rows,
        "lead_type_counts": lead_type_counts,
        "score_stats": score_stats,
        "territory_counts": territory_counts,
        "territory_cities": territory_cities,
    }
