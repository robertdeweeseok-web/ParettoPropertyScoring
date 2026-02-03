"""
FastAPI application entry point for Paretto Property Scoring.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import export, mapping, presets, scoring, upload
from app.core.config import settings
from app.models.database import close_db, init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    await init_db()
    yield
    # Shutdown
    await close_db()


app = FastAPI(
    title=settings.API_TITLE,
    version=settings.API_VERSION,
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(upload.router, prefix="/api", tags=["upload"])
app.include_router(mapping.router, prefix="/api/mapping", tags=["mapping"])
app.include_router(scoring.router, prefix="/api", tags=["scoring"])
app.include_router(export.router, prefix="/api", tags=["export"])
app.include_router(presets.router, prefix="/api/presets", tags=["presets"])


@app.get("/")
async def root():
    """Health check endpoint."""
    return {"status": "healthy", "version": settings.API_VERSION}


@app.get("/api/health")
async def health():
    """API health check."""
    return {"status": "healthy"}
