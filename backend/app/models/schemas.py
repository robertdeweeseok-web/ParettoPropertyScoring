"""
Pydantic models for API request/response schemas.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ============== Column Mapping ==============

class ColumnMapping(BaseModel):
    """Mapping from canonical field names to source column names."""
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    owner_name: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    value_or_arv: Optional[str] = None
    ownership_years: Optional[str] = None
    list_id: Optional[str] = None
    tag_id: Optional[str] = None
    auction_date: Optional[str] = None
    preforeclosure_date: Optional[str] = None
    list_added_date: Optional[str] = None
    mailing_address: Optional[str] = None
    mailing_city: Optional[str] = None
    mailing_state: Optional[str] = None
    mailing_zip: Optional[str] = None


class MappingSuggestion(BaseModel):
    """A suggested column mapping with confidence score."""
    column: Optional[str]
    confidence: int
    required: bool


class MappingSuggestions(BaseModel):
    """All mapping suggestions for a CSV upload."""
    suggestions: Dict[str, MappingSuggestion]
    source_columns: List[str]


# ============== Upload ==============

class UploadResponse(BaseModel):
    """Response after CSV upload."""
    file_id: str
    columns: List[str]
    row_count: int
    preview: List[Dict[str, Any]]
    suggestions: Dict[str, MappingSuggestion]


# ============== Scoring ==============

class ScoreRequest(BaseModel):
    """Request to score uploaded data."""
    file_id: str
    mapping: ColumnMapping
    config_name: Optional[str] = None  # Use named preset, or None for default


class ScoreResult(BaseModel):
    """Individual scored lead."""
    data: Dict[str, Any]


class SummaryStats(BaseModel):
    """Summary statistics for scored results."""
    total_rows: int
    lead_type_counts: Dict[str, int]
    score_stats: Dict[str, int]
    territory_counts: Dict[int, int]
    territory_cities: Dict[int, List[str]] = {}
    duplicates_removed: int = 0
    available_routes: List[str] = []


class ScoreResponse(BaseModel):
    """Response with scored results."""
    results: List[Dict[str, Any]]
    summary: SummaryStats


# ============== Filtering ==============

class FilterRequest(BaseModel):
    """Filter parameters for results."""
    territories: Optional[List[int]] = None
    lead_types: Optional[List[str]] = None
    routes: Optional[List[str]] = None
    top_n: Optional[int] = None
    top_percent: Optional[float] = None
    max_per_territory: Optional[int] = None


# ============== Export ==============

class ExportRequest(BaseModel):
    """Request to export filtered results."""
    file_id: str
    filters: Optional[FilterRequest] = None


# ============== Presets ==============

class UrgencyTier(BaseModel):
    """A single urgency scoring tier."""
    max_days: float
    points: int


class OwnershipTier(BaseModel):
    """A single ownership scoring tier."""
    min_years: int
    points: int


class ValueBand(BaseModel):
    """A value scoring band."""
    min: int
    max: int
    points: int


class PenaltyConfig(BaseModel):
    """Penalty configuration."""
    threshold: int
    points: int


class UrgencyConfig(BaseModel):
    """Urgency scoring configuration."""
    foreclosure: List[UrgencyTier]
    foreclosure_past: int
    preforeclosure: List[UrgencyTier]
    preforeclosure_no_date: int


class ScoringConfig(BaseModel):
    """Complete scoring configuration."""
    urgency_tiers: UrgencyConfig
    ownership_tiers: List[OwnershipTier]
    value_bands: List[ValueBand]
    penalty: PenaltyConfig
    territory_priorities: Dict[str, Any]
    default_territory_priority: int
    location_points: Dict[str, int]


class PresetCreate(BaseModel):
    """Request to create a new preset."""
    name: str = Field(..., min_length=1, max_length=100)
    config: Dict[str, Any]


class PresetUpdate(BaseModel):
    """Request to update a preset."""
    config: Dict[str, Any]


class PresetResponse(BaseModel):
    """Response for a single preset."""
    id: int
    name: str
    config: Dict[str, Any]
    created_at: datetime
    updated_at: datetime


class PresetListResponse(BaseModel):
    """Response for listing presets."""
    presets: List[PresetResponse]
