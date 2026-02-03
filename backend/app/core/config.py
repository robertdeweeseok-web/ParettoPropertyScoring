"""
Application configuration.
"""

import os
from typing import List


class Settings:
    """Application settings loaded from environment variables."""

    # API settings
    API_TITLE: str = "Property Scoring Tool API"
    API_VERSION: str = "1.0.0"

    # File upload settings
    MAX_FILE_SIZE: int = int(os.environ.get("MAX_FILE_SIZE", 10 * 1024 * 1024))  # 10 MB
    MAX_ROWS: int = int(os.environ.get("MAX_ROWS", 2000))  # Max rows to process
    UPLOAD_DIR: str = os.environ.get("UPLOAD_DIR", "./data/uploads")

    # Database settings
    DATABASE_PATH: str = os.environ.get("DATABASE_PATH", "./data/presets.db")

    # CORS settings
    CORS_ORIGINS: List[str] = os.environ.get(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001,http://127.0.0.1:3001"
    ).split(",")

    def __init__(self):
        # Ensure directories exist
        os.makedirs(self.UPLOAD_DIR, exist_ok=True)
        os.makedirs(os.path.dirname(self.DATABASE_PATH) or ".", exist_ok=True)


settings = Settings()
