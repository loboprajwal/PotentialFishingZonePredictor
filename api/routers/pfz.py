"""
api/routers/pfz.py
Endpoints:
  GET /api/pfz/daily?date=YYYY-MM-DD          → GeoJSON zone polygons
  GET /api/pfz/nodes?date=YYYY-MM-DD          → per-node JSON advisory
  GET /api/pfz/raster?date=YYYY-MM-DD         → raw probability CSV
  GET /api/pfz/available                      → list of dates with data
"""
import json
from datetime import date
from pathlib import Path
from typing import Optional

import pandas as pd
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse, FileResponse

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config.settings import TILES_DIR

router = APIRouter()


def _resolve_date(d: Optional[str]) -> date:
    """Use provided date or find the most recent available."""
    if d:
        return date.fromisoformat(d)
    # Find latest available GeoJSON
    geojsons = sorted(TILES_DIR.glob("pfz_20*.geojson"))
    if geojsons:
        stem = geojsons[-1].stem  # pfz_2025-04-01
        return date.fromisoformat(stem.replace("pfz_", ""))
    return date.today()


@router.get("/available")
def list_available_dates():
    """List all dates for which PFZ data has been generated."""
    files = sorted(TILES_DIR.glob("pfz_20*.geojson"))
    dates = [f.stem.replace("pfz_", "") for f in files]
    return {"available_dates": dates, "count": len(dates)}


@router.get("/daily")
def get_pfz_daily(date_str: Optional[str] = Query(None, alias="date")):
    """Return PFZ GeoJSON for the given date."""
    target = _resolve_date(date_str)
    path   = TILES_DIR / f"pfz_{target}.geojson"

    if not path.exists():
        raise HTTPException(
            404,
            detail=(
                f"No PFZ data for {target}. "
                f"Run: python pipeline/05_run_inference.py --date {target}"
            ),
        )
    with open(path) as f:
        return JSONResponse(content=json.load(f))


@router.get("/nodes")
def get_pfz_nodes(date_str: Optional[str] = Query(None, alias="date")):
    """Return per-node advisory JSON for the given date."""
    target = _resolve_date(date_str)
    path   = TILES_DIR / f"pfz_nodes_{target}.json"

    if not path.exists():
        raise HTTPException(404, detail=f"No node advisories for {target}")

    with open(path) as f:
        data = json.load(f)
    return JSONResponse(content={"date": str(target), "nodes": data, "count": len(data)})


@router.get("/raster")
def get_pfz_raster(date_str: Optional[str] = Query(None, alias="date")):
    """Return raw probability raster CSV."""
    target = _resolve_date(date_str)
    path   = TILES_DIR / f"pfz_{target}_raster.csv"

    if not path.exists():
        raise HTTPException(404, detail=f"No raster for {target}")

    df = pd.read_csv(path)
    return {
        "date":    str(target),
        "cells":   len(df),
        "pfz_pct": round(df["pfz_zone"].mean() * 100, 1),
        "data":    df.to_dict(orient="records"),
    }


@router.get("/summary")
def get_pfz_summary(date_str: Optional[str] = Query(None, alias="date")):
    """Quick summary stats for a date."""
    target = _resolve_date(date_str)
    raster_path = TILES_DIR / f"pfz_{target}_raster.csv"

    if not raster_path.exists():
        raise HTTPException(404, detail=f"No raster for {target}")

    df = pd.read_csv(raster_path)
    pfz_cells = df[df["pfz_zone"] == 1]

    top_species = (
        pfz_cells["dominant_species"].value_counts().head(5).to_dict()
        if "dominant_species" in pfz_cells.columns else {}
    )
    return {
        "date":             str(target),
        "total_cells":      len(df),
        "pfz_cells":        int(df["pfz_zone"].sum()),
        "pfz_pct":          round(float(df["pfz_zone"].mean()) * 100, 1),
        "mean_probability": round(float(df["pfz_probability"].mean()), 3),
        "max_probability":  round(float(df["pfz_probability"].max()), 3),
        "top_dominant_species": top_species,
    }


@router.get("/habitat")
def get_habitat_zones(date_str: Optional[str] = Query(None, alias="date")):
    """
    Return predicted habitat suitability zones based on environmental variables.
    These are cells with pfz_probability >= 0.40 (lower than PFZ threshold of 0.55),
    representing areas where ocean conditions are favourable but not yet designated PFZ.
    Returned as GeoJSON FeatureCollection with habitat_score and SST metadata.
    """
    target = _resolve_date(date_str)

    # Try dedicated habitat file first, then fall back to raster CSV
    habitat_path = TILES_DIR / f"pfz_habitat_{target}.geojson"
    if habitat_path.exists():
        with open(habitat_path) as f:
            return JSONResponse(content=json.load(f))

    # Build on-the-fly from raster CSV
    raster_path = TILES_DIR / f"pfz_{target}_raster.csv"
    if not raster_path.exists():
        raise HTTPException(
            404,
            detail=f"No raster for {target}. Run pipeline/05_run_inference.py --date {target}"
        )

    import numpy as np

    df = pd.read_csv(raster_path)

    # Habitat = cells above 0.40 but NOT already classified as PFZ
    HABITAT_THRESHOLD = 0.40
    PFZ_THRESHOLD     = 0.55
    habitat_df = df[
        (df["pfz_probability"] >= HABITAT_THRESHOLD) &
        (df["pfz_probability"] <  PFZ_THRESHOLD)
    ].copy()

    if habitat_df.empty:
        return JSONResponse(content={"type": "FeatureCollection", "features": []})

    GRID_RES = 0.1
    half = GRID_RES / 2
    features = []

    for _, row in habitat_df.iterrows():
        lat = float(row["lat_grid"])
        lon = float(row["lon_grid"])
        coords = [[
            [lon - half, lat - half], [lon + half, lat - half],
            [lon + half, lat + half], [lon - half, lat + half],
            [lon - half, lat - half],
        ]]
        props = {
            "habitat_score":    round(float(row["pfz_probability"]), 3),
            "dominant_species": str(row.get("dominant_species", "")),
            "date":             str(target),
        }
        # Include SST/env cols if the extended raster was saved
        for env_col in ["thetao_mean", "chl_mean", "so_mean", "ph_mean"]:
            if env_col in row.index and pd.notna(row[env_col]):
                props[env_col] = round(float(row[env_col]), 3)
        features.append({
            "type": "Feature",
            "geometry":   {"type": "Polygon", "coordinates": coords},
            "properties": props,
        })

    geojson = {"type": "FeatureCollection", "features": features}
    return JSONResponse(content=geojson)
