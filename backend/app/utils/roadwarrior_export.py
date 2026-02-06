"""
Road Warrior export format utilities.

Converts scored leads to Road Warrior CSV format.
"""

import re
from datetime import date, datetime
from typing import Any, Optional, Tuple

import pandas as pd

from .date_parser import format_date_short


def split_address(address: str) -> Tuple[str, str]:
    """
    Split address into house number and street name.

    Examples:
    - "2990 Greenleaf Dr" -> ("2990", "Greenleaf Dr")
    - "123 N Barnes Ave" -> ("123", "N Barnes Ave")

    Args:
        address: Full street address

    Returns:
        Tuple of (house_number, street_name)
    """
    if not address or pd.isna(address):
        return ("", "")

    address = str(address).strip()

    # Match leading numbers (house number)
    match = re.match(r"^(\d+)\s+(.+)$", address)
    if match:
        return (match.group(1), match.group(2))

    # No number found, return whole address as street name
    return ("", address)


def get_lead_type_letter(lead_type: str) -> str:
    """
    Get single letter code for lead type.

    Args:
        lead_type: 'AUCTION', 'PREFORECLOSURE', 'PROBATE', or 'OTHER'

    Returns:
        'A', 'F', 'P', or 'O'
    """
    if lead_type == "AUCTION":
        return "A"
    elif lead_type == "PREFORECLOSURE":
        return "F"
    elif lead_type == "PROBATE":
        return "P"
    else:
        return "O"  # Other (Equity, etc.)


def get_lead_color(lead_type: str) -> str:
    """
    Get Road Warrior color for lead type.

    Args:
        lead_type: 'AUCTION', 'PREFORECLOSURE', or 'OTHER'

    Returns:
        'Red', 'Yellow', or 'Orange'
    """
    if lead_type == "AUCTION":
        return "Red"
    elif lead_type == "PREFORECLOSURE":
        return "Yellow"
    else:
        return "Orange"  # Other leads (Probate, Equity, etc.)


def format_name_field(
    lead_type: str,
    knock_score: int,
    first_name: str,
    auction_date: Optional[date] = None
) -> str:
    """
    Format the Name field for Road Warrior.

    Format: [Type][Score] [FirstName] [AuctionDate if applicable]

    Examples:
    - "A91 Brandon 2/4" (Auction with date)
    - "F50 Ronnie" (Foreclosure, no date)
    - "O35 Steve" (Other/Probate)

    Args:
        lead_type: 'AUCTION', 'PREFORECLOSURE', or 'OTHER'
        knock_score: The computed Knock Score
        first_name: First name of owner
        auction_date: Auction date (optional, for auctions)

    Returns:
        Formatted name string
    """
    type_letter = get_lead_type_letter(lead_type)
    name = str(first_name).strip() if first_name and pd.notna(first_name) else "Unknown"

    # Capitalize first letter of name
    if name:
        name = name.capitalize()

    result = f"{type_letter}{knock_score} {name}"

    # Add auction date for auctions
    if lead_type == "AUCTION" and auction_date:
        date_short = format_date_short(auction_date)
        if date_short:
            result = f"{result} {date_short}"

    return result


def convert_to_roadwarrior(df: pd.DataFrame) -> pd.DataFrame:
    """
    Convert scored DataFrame to Road Warrior format.

    Road Warrior columns:
    - Name: [Type][Score] [FirstName] [AuctionDate]
    - Building/House Number
    - Street Name
    - City
    - State/Region
    - Postal
    - Country
    - Color
    - Phone (empty)
    - Note (empty)
    - Latitude (empty)
    - Longitude (empty)
    - Visit Time (empty)

    Args:
        df: Scored DataFrame with all computed columns

    Returns:
        DataFrame in Road Warrior format
    """
    rows = []

    for _, row in df.iterrows():
        # Get lead info
        lead_type = row.get("Lead_Type", "OTHER")
        knock_score = int(row.get("Knock_Score", 0))
        first_name = row.get("first_name", "")

        # Get auction date - only use for AUCTION leads
        # The auction_date should already be properly set from tag_id parsing
        # in normalize_dataframe. Only show date if it's actually present.
        auction_date = None
        if lead_type == "AUCTION":
            raw_date = row.get("auction_date")
            if raw_date is not None and pd.notna(raw_date):
                if isinstance(raw_date, datetime):
                    auction_date = raw_date.date()
                elif isinstance(raw_date, date):
                    auction_date = raw_date
                elif isinstance(raw_date, str) and raw_date.strip():
                    from .date_parser import parse_date
                    auction_date = parse_date(raw_date)

        # Format name field
        name = format_name_field(lead_type, knock_score, first_name, auction_date)

        # Get color
        color = get_lead_color(lead_type)

        # Clean fields - remove commas to avoid CSV quoting issues with Road Warrior
        def clean_field(val):
            if val is None or pd.isna(val):
                return ""
            return str(val).replace(",", " ").strip()

        # Use MAILING address for Road Warrior address fields (where to go knock)
        # Fall back to property address if mailing address is not available
        mailing_addr = row.get("mailing_address", "")
        if not mailing_addr or pd.isna(mailing_addr) or not str(mailing_addr).strip():
            mailing_addr = row.get("address", "")
        house_number, street_name = split_address(mailing_addr)

        # Use mailing city/state/zip, fall back to property city/state/zip
        mailing_city = row.get("mailing_city", "")
        if not mailing_city or pd.isna(mailing_city) or not str(mailing_city).strip():
            mailing_city = row.get("city", "")
        city = clean_field(mailing_city)

        mailing_state = row.get("mailing_state", "")
        if not mailing_state or pd.isna(mailing_state) or not str(mailing_state).strip():
            mailing_state = row.get("state", "OK")
        state = clean_field(mailing_state)

        mailing_zip = row.get("mailing_zip", "")
        if not mailing_zip or pd.isna(mailing_zip) or not str(mailing_zip).strip():
            mailing_zip = row.get("zip_code", "")
        zip_code = clean_field(mailing_zip)

        # Property address goes in Note field (so you know which property it is)
        property_address = clean_field(row.get("address", ""))
        property_city = clean_field(row.get("city", ""))
        note = f"Property: {property_address} {property_city}".strip() if property_address else ""

        # Skip rows with obviously bad data
        if len(city) < 3 or len(state) != 2:
            continue

        # Skip rows with invalid house numbers (empty, 0, or non-numeric)
        if not house_number or house_number == "0" or house_number.strip() == "":
            continue

        # Build Road Warrior row
        rw_row = {
            "Name": name,
            "Building/House Number": house_number,
            "Street Name": clean_field(street_name),
            "City": city,
            "State/Region": state,
            "Postal": zip_code,
            "Country": "US",
            "Color": color,
            "Phone": "",
            "Note": note,
            "Latitude": "",
            "Longitude": "",
            "Visit Time": "",
        }
        rows.append(rw_row)

    return pd.DataFrame(rows)


def export_roadwarrior_csv(df: pd.DataFrame) -> str:
    """
    Export scored DataFrame to Road Warrior CSV format.

    Road Warrior requires Windows-style line endings (CRLF).

    Args:
        df: Scored DataFrame

    Returns:
        CSV string in Road Warrior format with CRLF line endings
    """
    rw_df = convert_to_roadwarrior(df)
    # Road Warrior requires Windows-style line endings (\r\n)
    return rw_df.to_csv(index=False, lineterminator='\r\n')


def export_roadwarrior_xlsx(df: pd.DataFrame) -> bytes:
    """
    Export scored DataFrame to Road Warrior XLSX format.

    Road Warrior requires .xlsx files, not .csv.

    Args:
        df: Scored DataFrame

    Returns:
        XLSX file as bytes
    """
    import io

    rw_df = convert_to_roadwarrior(df)

    # Create Excel file in memory
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        rw_df.to_excel(writer, index=False, sheet_name='Stops')

    output.seek(0)
    return output.getvalue()
