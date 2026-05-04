"""
config/settings.py
All configuration loaded from .env in one place.
Every pipeline/api file imports from here — never reads .env directly.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env relative to this file's location
_ENV_PATH = Path(__file__).parent / ".env"
load_dotenv(_ENV_PATH)

# ── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR    = Path(__file__).parent.parent
DATA_DIR    = Path(os.getenv("DATA_DIR",    BASE_DIR / "data"))
MODELS_DIR  = Path(os.getenv("MODELS_DIR",  BASE_DIR / "data/models"))
TILES_DIR   = Path(os.getenv("TILES_DIR",   BASE_DIR / "data/tiles"))
CMFRI_DB    = Path(os.getenv("CMFRI_DB",    BASE_DIR / "data/raw/cmfri/ecofish_golden.db"))
OCC_DIR     = DATA_DIR / "raw" / "occurrences"
SAT_DIR     = DATA_DIR / "raw" / "satellite"
PROC_DIR    = DATA_DIR / "processed"

# Create dirs if missing
for d in [OCC_DIR, SAT_DIR, PROC_DIR, MODELS_DIR, TILES_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# ── Credentials ──────────────────────────────────────────────────────────────
GBIF_USER   = os.getenv("GBIF_USER",  "")
GBIF_PWD    = os.getenv("GBIF_PWD",   "")
GBIF_EMAIL  = os.getenv("GBIF_EMAIL", "")
CMEMS_USER  = os.getenv("CMEMS_USER", "")
CMEMS_PWD   = os.getenv("CMEMS_PWD",  "")

# ── Study area ───────────────────────────────────────────────────────────────
LAT_MIN = float(os.getenv("LAT_MIN", 5.0))
LAT_MAX = float(os.getenv("LAT_MAX", 37.0))
LON_MIN = float(os.getenv("LON_MIN", 68.1))
LON_MAX = float(os.getenv("LON_MAX", 97.4))
GRID_RES = float(os.getenv("GRID_RES", 0.1))   # degrees per cell

INDIA_WKT = (
    f"POLYGON(({LON_MIN} {LAT_MIN},{LON_MAX} {LAT_MIN},"
    f"{LON_MAX} {LAT_MAX},{LON_MIN} {LAT_MAX},{LON_MIN} {LAT_MIN}))"
)

# ── Pipeline ─────────────────────────────────────────────────────────────────
YEAR_START      = int(os.getenv("YEAR_START", 2005))
YEAR_END        = int(os.getenv("YEAR_END",   2025))
PFZ_THRESHOLD   = float(os.getenv("PFZ_THRESHOLD", 0.55))

# ── API ──────────────────────────────────────────────────────────────────────
API_HOST     = os.getenv("API_HOST", "0.0.0.0")
API_PORT     = int(os.getenv("API_PORT", 8000))
CORS_ORIGINS = os.getenv("CORS_ORIGINS",
               "http://localhost:5173,http://localhost:3000").split(",")
