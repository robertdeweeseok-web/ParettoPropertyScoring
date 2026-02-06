"""
Scoring endpoints.
"""

from typing import Any, Dict, List, Optional, Set

import pandas as pd
from fastapi import APIRouter, HTTPException

from app.core.column_mapper import apply_mapping, validate_mapping
from app.core.defaults import get_default_config
from app.core.scoring_engine import get_summary_stats, score
from app.core.territory import has_standalone_s  # kept for backward compat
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


def _row_matches_route_cities(row: pd.Series, route_cities: List[str]) -> bool:
    """Check if a row's city (and OKC direction) matches any city key in a route."""
    from app.core.territory import _get_okc_direction_from_address, _get_okc_direction_from_zip

    city = str(row.get("city", "")).strip().lower()

    for key in route_cities:
        if ":" in key:
            # OKC direction key, e.g. "oklahoma city:sw"
            base_city, route_dir = key.split(":", 1)
            if city != base_city:
                continue
            # Detect actual direction from address, with zip fallback
            address = str(row.get("address", ""))
            detected = _get_okc_direction_from_address(address)
            if detected is None:
                detected = _get_okc_direction_from_zip(row.get("zip_code"))
            # Match: sw route matches sw/se/s directions, nw matches nw/n/w/None
            if route_dir == "sw" and detected in ("sw", "se", "s"):
                return True
            elif route_dir == "nw" and detected in ("nw", "n", "w", None):
                return True
            elif route_dir == "ne" and detected == "ne":
                return True
        else:
            if city == key:
                return True
    return False


def apply_filters(df, filters: Optional[FilterRequest], config: Optional[dict] = None):
    """Apply filters to scored DataFrame."""
    if filters is None:
        return df

    result = df.copy()

    # Filter by route (city-based)
    if filters.routes and config:
        routes_config = config.get("routes", {})
        # Collect all city keys from selected routes
        all_route_cities: List[str] = []
        for route_name in filters.routes:
            all_route_cities.extend(routes_config.get(route_name, []))
        if all_route_cities:
            mask = result.apply(lambda row: _row_matches_route_cities(row, all_route_cities), axis=1)
            result = result[mask]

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

    # Remove duplicates by address, keeping the highest scoring row
    if "address" in scored_df.columns:
        before_count = len(scored_df)
        scored_df = (
            scored_df
            .sort_values("Knock_Score", ascending=False)
            .drop_duplicates(subset=["address"], keep="first")
            .sort_values(
                by=["Territory_Priority", "Knock_Score"],
                ascending=[True, False],
            )
            .reset_index(drop=True)
        )
        dupes_removed = before_count - len(scored_df)
    else:
        dupes_removed = 0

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
    available_routes = list(config.get("routes", {}).keys())
    summary = SummaryStats(
        total_rows=stats["total_rows"],
        lead_type_counts=stats["lead_type_counts"],
        score_stats=stats["score_stats"],
        territory_counts=stats["territory_counts"],
        territory_cities=stats.get("territory_cities", {}),
        duplicates_removed=dupes_removed,
        available_routes=available_routes,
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
    config = scored_results[file_id].get("config")

    # Apply filters
    filtered_df = apply_filters(scored_df, filters, config)

    # Convert to response format
    results = filtered_df.to_dict(orient="records")

    # Handle NaN values and dates
    for row in results:
        for key, value in row.items():
            if hasattr(value, "isoformat"):
                row[key] = value.isoformat()
            elif value != value:  # NaN check
                row[key] = None

    # Get summary stats (from full scored data for consistent territory cities)
    stats = get_summary_stats(scored_df)
    available_routes = list(config.get("routes", {}).keys()) if config else []
    summary = SummaryStats(
        total_rows=stats["total_rows"],
        lead_type_counts=stats["lead_type_counts"],
        score_stats=stats["score_stats"],
        territory_counts=stats["territory_counts"],
        territory_cities=stats.get("territory_cities", {}),
        available_routes=available_routes,
    )

    return ScoreResponse(results=results, summary=summary)


def get_scored_df(file_id: str):
    """Get scored DataFrame for a file."""
    if file_id not in scored_results:
        raise HTTPException(status_code=404, detail="Scored results not found")
    return scored_results[file_id]["df"]
