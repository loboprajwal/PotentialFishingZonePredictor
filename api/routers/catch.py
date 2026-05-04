"""api/routers/catch.py"""
import sqlite3
import sys
from pathlib import Path
from typing import Optional

import pandas as pd
from fastapi import APIRouter, HTTPException, Query

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config.settings import CMFRI_DB

router = APIRouter()


@router.get("/history")
def get_catch_history(
    species: Optional[str] = Query(None),
    year_start: int = Query(2005),
    year_end: int = Query(2025),
):
    if not CMFRI_DB.exists():
        raise HTTPException(404, detail="CMFRI database not found")

    conn = sqlite3.connect(CMFRI_DB)
    if species:
        df = pd.read_sql(
            "SELECT * FROM cmfri_national_species WHERE scientific_name LIKE ? AND year BETWEEN ? AND ?",
            conn, params=[f"%{species.split()[0]}%", year_start, year_end]
        )
    else:
        df = pd.read_sql(
            "SELECT * FROM cmfri_national_species WHERE year BETWEEN ? AND ?",
            conn, params=[year_start, year_end]
        )
    conn.close()
    return {"count": len(df), "data": df.to_dict(orient="records")}


@router.get("/top-species")
def get_top_species(year: int = Query(2024), limit: int = Query(15)):
    if not CMFRI_DB.exists():
        raise HTTPException(404, detail="CMFRI database not found")
    conn = sqlite3.connect(CMFRI_DB)
    df = pd.read_sql(
        "SELECT scientific_name, species_common_name, SUM(catch_tonnes) as total_catch "
        "FROM cmfri_national_species WHERE year=? GROUP BY scientific_name "
        "ORDER BY total_catch DESC LIMIT ?",
        conn, params=[year, limit]
    )
    conn.close()
    return df.to_dict(orient="records")
