"""
Column mapping utilities for the Property Scoring Tool.

Provides fuzzy matching to map CSV columns to canonical field names.
"""

from typing import Any, Dict, List, Optional, Tuple

from rapidfuzz import fuzz, process

# Canonical field names and their common aliases/variations
CANONICAL_FIELDS = {
    "first_name": [
        "first name", "first_name", "firstname", "first_name_1",
        "first name 1", "fname", "given name"
    ],
    "last_name": [
        "last name", "last_name", "lastname", "last_name_1",
        "last name 1", "lname", "surname", "family name"
    ],
    "owner_name": [
        "owner", "owner name", "owner_name", "owner_full_name",
        "seller", "seller name", "full name", "contact name"
    ],
    "address": [
        "address", "street", "street address", "property address",
        "street_address", "prop address", "property_address",
        "property street address", "property_street_address"
    ],
    "city": [
        "city", "city name", "municipality", "town",
        "property city", "property_city"
    ],
    "state": [
        "state", "st", "state code", "state_code",
        "property state", "property_state", "property_state"
    ],
    "zip_code": [
        "zip", "zip code", "zipcode", "zip_code", "postal",
        "postal code", "property zip", "property_zip_code"
    ],
    "value_or_arv": [
        "value", "arv", "estimated value", "market value",
        "property value", "assessed value", "price", "value_or_arv",
        "est value", "est. value", "estimated_value", "fair market value",
        "property estimated value", "property_estimated_value"
    ],
    "ownership_years": [
        "ownership years", "years owned", "ownership_years",
        "tenure", "years of ownership", "owner tenure", "length owned",
        "ownership duration", "ownershipduration",
        "lastsaleinfo.ownershipduration", "lastsaleinfo ownershipduration"
    ],
    "list_id": [
        "list id", "listid", "list_id", "list type", "list name",
        "lead type", "leadtype", "lead_type", "type"
    ],
    "tag_id": [
        "tag id", "tagid", "tag_id", "tags", "tag"
    ],
    "auction_date": [
        "auction date", "auction_date", "foreclosure date",
        "fc date", "trustee_sale_date", "sheriff_sale_date",
        "scheduled auction", "auction scheduled"
    ],
    "preforeclosure_date": [
        "preforeclosure date", "preforeclosure_date", "pre foreclosure date",
        "lis pendens date", "nod date", "notice date", "default date"
    ],
    "list_added_date": [
        "list added date", "list_added_date", "date added",
        "added date", "created date", "import date", "lead date"
    ],
    "mailing_address": [
        "mailing address", "mailing street address", "mailing_street_address",
        "mail address", "mail street address", "mailing_address"
    ],
    "mailing_city": [
        "mailing city", "mailing_city", "mail city"
    ],
    "mailing_state": [
        "mailing state", "mailing_state", "mail state"
    ],
    "mailing_zip": [
        "mailing zip", "mailing zip code", "mailing_zip_code",
        "mailing zipcode", "mailing_zip", "mail zip"
    ],
}

# Required vs optional fields
REQUIRED_FIELDS = ["first_name", "address", "city"]
OPTIONAL_FIELDS = [
    "last_name", "owner_name", "state", "zip_code", "value_or_arv",
    "ownership_years", "list_id", "tag_id",
    "auction_date", "preforeclosure_date", "list_added_date",
    "mailing_address", "mailing_city", "mailing_state", "mailing_zip"
]


def normalize_column_name(col: str) -> str:
    """
    Normalize a column name for comparison.

    Converts to lowercase, replaces separators with spaces.
    """
    return col.lower().replace("_", " ").replace("-", " ").strip()


def suggest_mapping(
    source_columns: List[str],
    threshold: int = 70
) -> Dict[str, Dict[str, Any]]:
    """
    Suggest mappings from source columns to canonical fields.

    Uses fuzzy string matching to find likely matches.

    Args:
        source_columns: List of column names from the uploaded CSV
        threshold: Minimum similarity score (0-100) to suggest a mapping

    Returns:
        Dict mapping canonical field names to suggested source columns
        with confidence scores. Example:
        {
            "owner_name": {"column": "Owner Name", "confidence": 95},
            "address": {"column": "Property Address", "confidence": 88},
            ...
        }
    """
    suggestions = {}
    used_columns = set()

    # Normalize source columns for matching
    normalized_sources = {normalize_column_name(col): col for col in source_columns}
    normalized_list = list(normalized_sources.keys())

    # For each canonical field, find the best matching source column
    for canonical, aliases in CANONICAL_FIELDS.items():
        best_match = None
        best_score = 0
        best_original = None

        for alias in aliases:
            # Check for exact match first
            if alias in normalized_sources:
                if normalized_sources[alias] not in used_columns:
                    best_match = alias
                    best_score = 100
                    best_original = normalized_sources[alias]
                    break

            # Fuzzy match against all source columns
            matches = process.extract(
                alias,
                normalized_list,
                scorer=fuzz.ratio,
                score_cutoff=threshold,
                limit=5
            )

            for match, score, *_ in matches:
                original = normalized_sources[match]
                if original not in used_columns and score > best_score:
                    best_match = match
                    best_score = score
                    best_original = original

        if best_match and best_score >= threshold:
            suggestions[canonical] = {
                "column": best_original,
                "confidence": int(best_score),  # Convert to int for Pydantic
                "required": canonical in REQUIRED_FIELDS
            }
            used_columns.add(best_original)
        else:
            # No good match found
            suggestions[canonical] = {
                "column": None,
                "confidence": 0,
                "required": canonical in REQUIRED_FIELDS
            }

    return suggestions


def validate_mapping(
    mapping: Dict[str, Optional[str]]
) -> Tuple[bool, List[str]]:
    """
    Validate that a column mapping has all required fields.

    Args:
        mapping: Dict mapping canonical field names to source column names

    Returns:
        Tuple of (is_valid, list of missing required fields)
    """
    missing = []
    for field in REQUIRED_FIELDS:
        if field not in mapping or mapping[field] is None:
            missing.append(field)

    return len(missing) == 0, missing


def apply_mapping(
    df: "pd.DataFrame",
    mapping: Dict[str, Optional[str]],
    default_state: str = "OK"
) -> "pd.DataFrame":
    """
    Apply column mapping to a DataFrame.

    Renames columns according to mapping and adds missing optional columns.

    Args:
        df: Source DataFrame with original column names
        mapping: Dict mapping canonical field names to source column names
        default_state: Default value for state if not provided

    Returns:
        New DataFrame with canonical column names
    """
    import pandas as pd

    result = pd.DataFrame()

    # Map columns
    for canonical, source in mapping.items():
        if source and source in df.columns:
            result[canonical] = df[source]
        else:
            # Add empty column for missing fields
            result[canonical] = None

    # Apply default state if not mapped
    if "state" in result.columns and result["state"].isna().all():
        result["state"] = default_state

    # Keep all original columns that weren't mapped
    mapped_sources = set(v for v in mapping.values() if v)
    for col in df.columns:
        if col not in mapped_sources:
            result[f"_original_{col}"] = df[col]

    return result
