"""
Database setup and operations for preset storage.

Uses SQLite for simple, file-based persistence.
"""

import json
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

import databases
from databases import Database

# Database path from environment or default
DATABASE_PATH = os.environ.get("DATABASE_PATH", "./data/presets.db")

# Ensure data directory exists
os.makedirs(os.path.dirname(DATABASE_PATH) if os.path.dirname(DATABASE_PATH) else ".", exist_ok=True)

# Database URL for SQLite
DATABASE_URL = f"sqlite:///{DATABASE_PATH}"

# Database instance
database = Database(DATABASE_URL)


async def init_db():
    """Initialize the database and create tables if needed."""
    await database.connect()

    # Create presets table
    await database.execute("""
        CREATE TABLE IF NOT EXISTS presets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            config TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Create or update default preset to stay in sync with code
    from app.core.defaults import get_default_config

    default_config_json = json.dumps(get_default_config())
    default_exists = await database.fetch_one(
        "SELECT id FROM presets WHERE name = :name",
        {"name": "default"}
    )

    if default_exists:
        await database.execute(
            """
            UPDATE presets SET config = :config, updated_at = :updated_at
            WHERE name = :name
            """,
            {
                "name": "default",
                "config": default_config_json,
                "updated_at": datetime.utcnow(),
            }
        )
    else:
        await database.execute(
            """
            INSERT INTO presets (name, config, created_at, updated_at)
            VALUES (:name, :config, :created_at, :updated_at)
            """,
            {
                "name": "default",
                "config": default_config_json,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            }
        )


async def close_db():
    """Close the database connection."""
    await database.disconnect()


# ============== Preset CRUD Operations ==============

async def get_all_presets() -> List[Dict[str, Any]]:
    """Get all presets."""
    rows = await database.fetch_all(
        "SELECT id, name, config, created_at, updated_at FROM presets ORDER BY name"
    )
    return [
        {
            "id": row["id"],
            "name": row["name"],
            "config": json.loads(row["config"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }
        for row in rows
    ]


async def get_preset_by_name(name: str) -> Optional[Dict[str, Any]]:
    """Get a preset by name."""
    row = await database.fetch_one(
        "SELECT id, name, config, created_at, updated_at FROM presets WHERE name = :name",
        {"name": name}
    )
    if row:
        return {
            "id": row["id"],
            "name": row["name"],
            "config": json.loads(row["config"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }
    return None


async def create_preset(name: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """Create a new preset."""
    now = datetime.utcnow()
    await database.execute(
        """
        INSERT INTO presets (name, config, created_at, updated_at)
        VALUES (:name, :config, :created_at, :updated_at)
        """,
        {
            "name": name,
            "config": json.dumps(config),
            "created_at": now,
            "updated_at": now,
        }
    )
    return await get_preset_by_name(name)


async def update_preset(name: str, config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Update an existing preset."""
    now = datetime.utcnow()
    result = await database.execute(
        """
        UPDATE presets
        SET config = :config, updated_at = :updated_at
        WHERE name = :name
        """,
        {
            "name": name,
            "config": json.dumps(config),
            "updated_at": now,
        }
    )
    if result:
        return await get_preset_by_name(name)
    return None


async def delete_preset(name: str) -> bool:
    """Delete a preset by name. Cannot delete 'default' preset."""
    if name == "default":
        return False

    result = await database.execute(
        "DELETE FROM presets WHERE name = :name",
        {"name": name}
    )
    return result > 0
