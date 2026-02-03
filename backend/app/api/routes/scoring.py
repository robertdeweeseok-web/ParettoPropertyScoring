"""
Scoring endpoints.
"""

from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException

from app.core.column_mapper import apply_mapping, validate_mapping
from app.core.defaults import get_default_config
from app.core.scoring_engine import get_summary_stats, score
from app.models.database import get_preset_by_name
from app.models.schemas import (
    ColumnMapping,
    FilterRequest,
    ScoreRequest,
    ScoreResponse,
    SummaryStats,
)
from app.utils.csv_handler import normalize_dataframe

from .upload import get_uploaded_df

router = APIRouter()

# Store scored results for export
scored_results: Dict[str, Any] = {}


def apply_filters(df, filters: Optional[FilterRequest]):
    """Apply filters to scored DataFrame."""
    if filters is None:
        return df

    result = df.copy()

    # Filter by territory
    if filters.territories:
        result = result[result["Territory_Priority"].isin(filters.territories)]

    # Filter by lead type
    if filters.lead_types:
        result = result[result["Lead_Type"].isin(filters.lead_types)]

    # Cap per territory
    if filters.max_per_territory:
        result = result.groupby("Territory_Priority").head(filters.max_per_territory)

    # Top N
    if filters.top_n:
        result = result.head(filters.top_n)

    # Top percent
    if filters.top_percent:
        n = int(len(result) * filters.top_percent / 100)
        result = result.head(max(1, n))

    return result


@router.post("/score", response_model=ScoreResponse)
async def score_leads(request: ScoreRequest):
    """
    Score uploaded leads using the provided column mapping.

    Applies the scoring algorithm and returns results with summary stats.
    """
    # Get uploaded DataFrame
    df = get_uploaded_df(request.file_id)

    # Convert mapping to dict
    mapping = request.mapping.model_dump()

    # Validate mapping
    is_valid, missing = validate_mapping(mapping)
    if not is_valid:
        raise HTTPException(
            status_code=400,
            detail=f"Missing required columns: {', '.join(missing)}"
        )

    # Apply column mapping
    mapped_df = apply_mapping(df, mapping)

    # Normalize data (parse dates, convert numbers)
    normalized_df = normalize_dataframe(mapped_df, mapping)

    # Get scoring config
    if request.config_name:
        preset = await get_preset_by_name(request.config_name)
        if not preset:
            raise HTTPException(
                status_code=404,
                detail=f"Preset '{request.config_name}' not found"
            )
        config = preset["config"]
    else:
        config = get_default_config()

    # Score the leads
    scored_df = score(normalized_df, config)

    # Store for export
    scored_results[request.file_id] = {
        "df": scored_df,
        "config": config,
    }

    # Convert to response format
    results = scored_df.to_dict(orient="records")

    # Handle NaN values and dates
    for row in results:
        for key, value in row.items():
            if hasattr(value, "isoformat"):
                row[key] = value.isoformat()
            elif value != value:  # NaN check
                row[key] = None

    # Get summary stats
    stats = get_summary_stats(scored_df)
    summary = SummaryStats(
        total_rows=stats["total_rows"],
        lead_type_counts=stats["lead_type_counts"],
        score_stats=stats["score_stats"],
        territory_counts=stats["territory_counts"],
    )

    return ScoreResponse(results=results, summary=summary)


@router.post("/filter")
async def filter_results(file_id: str, filters: FilterRequest):
    """
    Apply filters to scored results.

    Returns filtered results with updated summary stats.
    """
    if file_id not in scored_results:
        raise HTTPException(status_code=404, detail="Scored results not found")

    scored_df = scored_results[file_id]["df"]

    # Apply filters
    filtered_df = apply_filters(scored_df, filters)

    # Convert to response format
    results = filtered_df.to_dict(orient="records")

    # Handle NaN values and dates
    for row in results:
        for key, value in row.items():
            if hasattr(value, "isoformat"):
                row[key] = value.isoformat()
            elif value != value:  # NaN check
                row[key] = None

    # Get summary stats
    stats = get_summary_stats(filtered_df)
    summary = SummaryStats(
        total_rows=stats["total_rows"],
        lead_type_counts=stats["lead_type_counts"],
        score_stats=stats["score_stats"],
        territory_counts=stats["territory_counts"],
    )

    return ScoreResponse(results=results, summary=summary)


def get_scored_df(file_id: str):
    """Get scored DataFrame for a file."""
    if file_id not in scored_results:
        raise HTTPException(status_code=404, detail="Scored results not found")
    return scored_results[file_id]["df"]
