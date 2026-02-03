"""
CSV upload endpoint.
"""

import os
import uuid
from typing import Any, Dict

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.core.column_mapper import suggest_mapping
from app.core.config import settings
from app.models.schemas import UploadResponse
from app.utils.csv_handler import get_preview, read_csv

router = APIRouter()

# In-memory storage for uploaded files (in production, use Redis or similar)
uploaded_files: Dict[str, Dict[str, Any]] = {}


@router.post("/upload", response_model=UploadResponse)
async def upload_csv(file: UploadFile = File(...)):
    """
    Upload a CSV file for processing.

    Returns file info, column names, preview data, and mapping suggestions.
    """
    # Validate file type
    if not file.filename.endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="Only CSV files are supported"
        )

    # Read file content
    content = await file.read()

    # Check file size
    if len(content) > settings.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size is {settings.MAX_FILE_SIZE // 1024 // 1024} MB"
        )

    # Parse CSV
    try:
        df, columns = read_csv(content)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Check row count
    if len(df) > settings.MAX_ROWS:
        raise HTTPException(
            status_code=400,
            detail=f"File has {len(df):,} rows. Maximum is {settings.MAX_ROWS:,} rows. Please split your file into smaller batches."
        )

    # Generate file ID
    file_id = str(uuid.uuid4())

    # Get mapping suggestions
    suggestions_dict = suggest_mapping(columns)

    # Convert suggestions to response format
    suggestions = {
        field: {
            "column": info["column"],
            "confidence": info["confidence"],
            "required": info["required"]
        }
        for field, info in suggestions_dict.items()
    }

    # Get preview rows
    preview = get_preview(df, rows=10)

    # Store file data in memory
    uploaded_files[file_id] = {
        "filename": file.filename,
        "df": df,
        "columns": columns,
    }

    # Also save to disk for persistence
    file_path = os.path.join(settings.UPLOAD_DIR, f"{file_id}.csv")
    with open(file_path, "wb") as f:
        f.write(content)

    return UploadResponse(
        file_id=file_id,
        columns=columns,
        row_count=len(df),
        preview=preview,
        suggestions=suggestions,
    )


def get_uploaded_df(file_id: str):
    """
    Get DataFrame for an uploaded file.

    Raises HTTPException if file not found.
    """
    if file_id in uploaded_files:
        return uploaded_files[file_id]["df"]

    # Try loading from disk
    file_path = os.path.join(settings.UPLOAD_DIR, f"{file_id}.csv")
    if os.path.exists(file_path):
        with open(file_path, "rb") as f:
            content = f.read()
        df, columns = read_csv(content)
        uploaded_files[file_id] = {
            "df": df,
            "columns": columns,
        }
        return df

    raise HTTPException(status_code=404, detail="File not found")
