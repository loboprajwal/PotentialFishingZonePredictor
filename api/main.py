"""
api/main.py
FastAPI application — serves PFZ data to the frontend.

Start with:  uvicorn api.main:app --reload --port 8000
"""
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

sys.path.insert(0, str(Path(__file__).parent.parent))
from config.settings import CORS_ORIGINS, TILES_DIR
from api.routers import pfz, species, catch

app = FastAPI(
    title="PFZ Advisory API",
    description="Potential Fishing Zone advisory for Indian coastline",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # HF Spaces — allow all origins
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount tile files as static (GeoJSON, rasters)
if TILES_DIR.exists():
    app.mount("/tiles", StaticFiles(directory=str(TILES_DIR)), name="tiles")

# Routers
app.include_router(pfz.router,     prefix="/api/pfz",     tags=["PFZ"])
app.include_router(species.router, prefix="/api/species", tags=["Species"])
app.include_router(catch.router,   prefix="/api/catch",   tags=["Catch"])


@app.get("/api/health")
def health():
    return {"status": "ok", "version": "1.0.0"}


# ── Serve the built React frontend (must be LAST) ─────────────────────────────
FRONTEND_DIST = Path(__file__).parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIST), html=True), name="frontend")
