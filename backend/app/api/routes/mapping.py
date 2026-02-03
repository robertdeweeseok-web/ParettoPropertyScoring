"""
Column mapping endpoints.
"""

from typing import Dict, List, Optional

from fastapi import APIRouter, HTTPException

from app.core.column_mapper import suggest_mapping, validate_mapping
from app.models.schemas import MappingSuggestions

router = APIRouter()


@router.post("/suggest", response_model=MappingSuggestions)
async def suggest_column_mapping(columns: List[str]):
    """
    Get mapping suggestions for a list of column names.

    Uses fuzzy matching to suggest mappings from source columns
    to canonical field names.
    """
    if not columns:
        raise HTTPException(status_code=400, detail="No columns provided")

    suggestions_dict = suggest_mapping(columns)

    # Convert to response format
    suggestions = {
        field: {
            "column": info["column"],
            "confidence": info["confidence"],
            "required": info["required"]
        }
        for field, info in suggestions_dict.items()
    }

    return MappingSuggestions(
        suggestions=suggestions,
        source_columns=columns,
    )


@router.post("/validate")
async def validate_column_mapping(mapping: Dict[str, Optional[str]]):
    """
    Validate that a column mapping has all required fields.

    Returns validation result and list of missing required fields.
    """
    is_valid, missing = validate_mapping(mapping)

    return {
        "valid": is_valid,
        "missing_required": missing,
    }
