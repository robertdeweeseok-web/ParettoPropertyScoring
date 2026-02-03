"""
Preset management endpoints.
"""

from fastapi import APIRouter, HTTPException

from app.models.database import (
    create_preset,
    delete_preset,
    get_all_presets,
    get_preset_by_name,
    update_preset,
)
from app.models.schemas import PresetCreate, PresetListResponse, PresetResponse, PresetUpdate
from app.core.defaults import get_default_config

router = APIRouter()


@router.get("", response_model=PresetListResponse)
async def list_presets():
    """
    List all available presets.
    """
    presets = await get_all_presets()
    return PresetListResponse(presets=presets)


@router.get("/default")
async def get_default_preset():
    """
    Get the default scoring configuration.
    """
    return {"config": get_default_config()}


@router.get("/{name}", response_model=PresetResponse)
async def get_preset(name: str):
    """
    Get a preset by name.
    """
    preset = await get_preset_by_name(name)
    if not preset:
        raise HTTPException(status_code=404, detail=f"Preset '{name}' not found")
    return preset


@router.post("", response_model=PresetResponse)
async def create_new_preset(request: PresetCreate):
    """
    Create a new preset.
    """
    # Check if name already exists
    existing = await get_preset_by_name(request.name)
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Preset '{request.name}' already exists"
        )

    preset = await create_preset(request.name, request.config)
    return preset


@router.put("/{name}", response_model=PresetResponse)
async def update_existing_preset(name: str, request: PresetUpdate):
    """
    Update an existing preset.
    """
    # Check if preset exists
    existing = await get_preset_by_name(name)
    if not existing:
        raise HTTPException(status_code=404, detail=f"Preset '{name}' not found")

    preset = await update_preset(name, request.config)
    return preset


@router.delete("/{name}")
async def delete_existing_preset(name: str):
    """
    Delete a preset by name.

    Cannot delete the 'default' preset.
    """
    if name == "default":
        raise HTTPException(
            status_code=400,
            detail="Cannot delete the default preset"
        )

    success = await delete_preset(name)
    if not success:
        raise HTTPException(status_code=404, detail=f"Preset '{name}' not found")

    return {"message": f"Preset '{name}' deleted successfully"}
