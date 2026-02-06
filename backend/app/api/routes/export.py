"""
Export endpoints.
"""

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
import io

from app.models.schemas import ExportRequest, FilterRequest
from app.utils.csv_handler import to_csv
from app.utils.roadwarrior_export import export_roadwarrior_csv, export_roadwarrior_xlsx

from .scoring import apply_filters, get_scored_df, scored_results

router = APIRouter()


@router.post("/export")
async def export_results(request: ExportRequest):
    """
    Export scored and filtered results as CSV.

    Returns a downloadable CSV file with all original and computed columns.
    """
    # Get scored DataFrame
    try:
        scored_df = get_scored_df(request.file_id)
    except HTTPException:
        raise HTTPException(status_code=404, detail="Scored results not found. Please score the data first.")

    # Apply filters if provided
    config = scored_results.get(request.file_id, {}).get("config")
    if request.filters:
        filtered_df = apply_filters(scored_df, request.filters, config)
    else:
        filtered_df = scored_df

    # Convert dates to strings for CSV
    export_df = filtered_df.copy()
    for col in export_df.columns:
        if export_df[col].dtype == "object":
            export_df[col] = export_df[col].apply(
                lambda x: x.isoformat() if hasattr(x, "isoformat") else x
            )

    # Generate CSV
    csv_content = to_csv(export_df)

    # Create streaming response
    return StreamingResponse(
        io.StringIO(csv_content),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=scored_leads_{request.file_id[:8]}.csv"
        }
    )


@router.get("/export/{file_id}")
async def export_results_get(file_id: str, format: str = Query("full", description="Export format: 'full' or 'roadwarrior'")):
    """
    Export scored results.

    Query params:
    - format: 'full' (all columns as CSV) or 'roadwarrior' (Road Warrior xlsx format)
    """
    try:
        scored_df = get_scored_df(file_id)
    except HTTPException:
        raise HTTPException(status_code=404, detail="Scored results not found")

    if format == "roadwarrior":
        # Export in Road Warrior CSV format
        csv_content = export_roadwarrior_csv(scored_df)
        return StreamingResponse(
            io.StringIO(csv_content),
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename=roadwarrior_{file_id[:8]}.csv"
            }
        )
    else:
        # Export full data as CSV
        export_df = scored_df.copy()
        for col in export_df.columns:
            if export_df[col].dtype == "object":
                export_df[col] = export_df[col].apply(
                    lambda x: x.isoformat() if hasattr(x, "isoformat") else x
                )
        csv_content = to_csv(export_df)
        return StreamingResponse(
            io.StringIO(csv_content),
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename=scored_leads_{file_id[:8]}.csv"
            }
        )


@router.post("/export/roadwarrior")
async def export_roadwarrior(request: ExportRequest):
    """
    Export scored and filtered results in Road Warrior format.

    Road Warrior format includes:
    - Name: [Type][Score] [FirstName] [AuctionDate]
    - Building/House Number
    - Street Name
    - City, State, Postal, Country
    - Color (Red=Auction, Yellow=Preforeclosure, Blue=Other)
    """
    # Get scored DataFrame
    try:
        scored_df = get_scored_df(request.file_id)
    except HTTPException:
        raise HTTPException(status_code=404, detail="Scored results not found. Please score the data first.")

    # Apply filters if provided
    config = scored_results.get(request.file_id, {}).get("config")
    if request.filters:
        filtered_df = apply_filters(scored_df, request.filters, config)
    else:
        filtered_df = scored_df

    # Generate Road Warrior CSV
    csv_content = export_roadwarrior_csv(filtered_df)

    return StreamingResponse(
        io.StringIO(csv_content),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=roadwarrior_{request.file_id[:8]}.csv"
        }
    )
