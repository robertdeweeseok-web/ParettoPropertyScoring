"""
CSV handling utilities for the Property Scoring Tool.

Provides functions for reading and writing CSV files with proper encoding handling.
"""

import io
from typing import Any, Dict, List, Optional, Tuple, Union

import pandas as pd

from .date_parser import (
    normalize_date_column,
    parse_auction_date_from_tag,
    parse_ownership_duration,
)

# Maximum file size (10 MB)
MAX_FILE_SIZE = 10 * 1024 * 1024

# Columns to normalize as dates
DATE_COLUMNS = ["auction_date", "preforeclosure_date", "list_added_date"]

# Columns to normalize as numbers
NUMERIC_COLUMNS = ["value_or_arv"]


def read_csv(
    file_content: Union[bytes, str],
    encoding: Optional[str] = None
) -> Tuple[pd.DataFrame, List[str]]:
    """
    Read a CSV file with automatic encoding detection.

    Args:
        file_content: Raw file content (bytes or string)
        encoding: Optional encoding override

    Returns:
        Tuple of (DataFrame, list of column names)

    Raises:
        ValueError: If file is too large or cannot be parsed
    """
    # Check file size
    if isinstance(file_content, bytes):
        if len(file_content) > MAX_FILE_SIZE:
            raise ValueError(f"File too large. Maximum size is {MAX_FILE_SIZE // 1024 // 1024} MB")

    # Try different encodings if not specified
    encodings = [encoding] if encoding else ["utf-8", "latin-1", "cp1252", "iso-8859-1"]

    df = None
    for enc in encodings:
        try:
            if isinstance(file_content, bytes):
                df = pd.read_csv(io.BytesIO(file_content), encoding=enc)
            else:
                df = pd.read_csv(io.StringIO(file_content), encoding=enc)
            break
        except UnicodeDecodeError:
            continue
        except Exception as e:
            raise ValueError(f"Failed to parse CSV: {e}")

    if df is None:
        raise ValueError("Could not decode file with any supported encoding")

    # Get column names
    columns = df.columns.tolist()

    return df, columns


def normalize_dataframe(
    df: pd.DataFrame,
    mapping: Dict[str, Optional[str]]
) -> pd.DataFrame:
    """
    Normalize a DataFrame with mapped columns.

    Converts date columns to proper dates and numeric columns to numbers.
    Also handles RESimpli-specific parsing:
    - Extracts auction dates from tag_id field
    - Parses ownership duration from "X Month" format

    Args:
        df: DataFrame with canonical column names
        mapping: The column mapping that was applied

    Returns:
        Normalized DataFrame
    """
    result = df.copy()

    # Normalize date columns
    for col in DATE_COLUMNS:
        if col in result.columns:
            result[col] = normalize_date_column(result[col])

    # Normalize numeric columns
    for col in NUMERIC_COLUMNS:
        if col in result.columns:
            result[col] = pd.to_numeric(result[col], errors="coerce")

            # Auto-detect if values are in thousands (e.g., 150 instead of 150000)
            # If median value is < 1000, assume values are in thousands
            if col == "value_or_arv":
                non_null_values = result[col].dropna()
                if len(non_null_values) > 0:
                    median_val = non_null_values.median()
                    if median_val < 1000:
                        # Values appear to be in thousands, multiply by 1000
                        result[col] = result[col] * 1000

    # Parse auction dates from tag_id
    # IMPORTANT: tag_id is the source of truth for auction dates in RESimpli data.
    # When tag_id has data for a row, the tag ALWAYS takes priority over the
    # auction_date column because the auction_date column may contain incorrect
    # or unrelated dates (e.g. a column that was fuzzy-matched incorrectly).
    if "tag_id" in result.columns:
        for idx, row in result.iterrows():
            tag_val = row.get("tag_id")
            if pd.notna(tag_val) and str(tag_val).strip():
                parsed_date = parse_auction_date_from_tag(tag_val)
                if parsed_date:
                    # Tag-parsed date overrides any existing auction_date
                    result.at[idx, "auction_date"] = parsed_date
                else:
                    # tag_id has data but NO auction date pattern in it.
                    # Clear any auction_date from the mapped column since the
                    # tag is the source of truth for this row.
                    result.at[idx, "auction_date"] = None

    # Parse ownership duration from "X Month" format
    if "ownership_years" in result.columns:
        result["ownership_years"] = result["ownership_years"].apply(parse_ownership_duration)

    return result


def to_csv(
    df: pd.DataFrame,
    include_index: bool = False
) -> str:
    """
    Convert a DataFrame to CSV string.

    Args:
        df: DataFrame to export
        include_index: Whether to include the index

    Returns:
        CSV string
    """
    return df.to_csv(index=include_index)


def get_preview(
    df: pd.DataFrame,
    rows: int = 10
) -> List[Dict[str, Any]]:
    """
    Get a preview of the DataFrame as a list of dicts.

    Args:
        df: DataFrame to preview
        rows: Number of rows to include

    Returns:
        List of row dicts
    """
    preview_df = df.head(rows).copy()

    # Convert to records, handling NaN values
    records = []
    for _, row in preview_df.iterrows():
        record = {}
        for col in preview_df.columns:
            val = row[col]
            if pd.isna(val):
                record[col] = None
            elif hasattr(val, "isoformat"):
                record[col] = val.isoformat()
            else:
                record[col] = val
        records.append(record)

    return records
