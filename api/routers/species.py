"""api/routers/species.py"""
import json
import sys
from pathlib import Path
from typing import Optional

import pandas as pd
from fastapi import APIRouter, HTTPException, Query

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config.settings import TILES_DIR, MODELS_DIR
from config.species_config import TARGET_SPECIES, SPECIES_BY_ID

router = APIRouter()


@router.get("/")
def list_species():
    return {
        "species": [
            {
                "id":              sp["id"],
                "scientific_name": sp["scientific_name"],
                "common_name":     sp["common_name"],
                "color":           sp["color"],
                "sst_range":       sp["sst_range"],
                "depth_max":       sp["depth_max"],
                "model_trained":   (MODELS_DIR / f"{sp['id']}_model.pkl").exists(),
            }
            for sp in TARGET_SPECIES
        ]
    }


@router.get("/{species_id}/metrics")
def get_species_metrics(species_id: str):
    if species_id not in SPECIES_BY_ID:
        raise HTTPException(404, detail=f"Unknown species: {species_id}")
    path = MODELS_DIR / f"{species_id}_metrics.json"
    if not path.exists():
        raise HTTPException(404, detail=f"Model not yet trained for {species_id}")
    with open(path) as f:
        return json.load(f)


@router.get("/{species_id}/map")
def get_species_probability_map(
    species_id: str,
    date_str: Optional[str] = Query(None, alias="date"),
):
    if species_id not in SPECIES_BY_ID:
        raise HTTPException(404, detail=f"Unknown species: {species_id}")

    # Find latest raster
    if date_str:
        raster_path = TILES_DIR / f"pfz_{date_str}_raster.csv"
    else:
        files = sorted(TILES_DIR.glob("pfz_20*_raster.csv"))
        if not files:
            raise HTTPException(404, detail="No raster data found")
        raster_path = files[-1]
        date_str = raster_path.stem.replace("pfz_", "").replace("_raster", "")

    if not raster_path.exists():
        raise HTTPException(404, detail=f"No raster for {date_str}")

    df = pd.read_csv(raster_path)
    prob_col = f"prob_{species_id}"
    if prob_col not in df.columns:
        raise HTTPException(404, detail=f"No probability column for {species_id} in raster")

    result = df[["lat_grid", "lon_grid", prob_col]].rename(
        columns={prob_col: "probability"}
    )
    return {
        "species_id": species_id,
        "date":       date_str,
        "cells":      len(result),
        "data":       result.to_dict(orient="records"),
    }
