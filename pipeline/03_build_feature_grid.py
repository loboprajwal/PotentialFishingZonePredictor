"""
pipeline/03_build_feature_grid.py
Merges occurrence data + satellite env + CMFRI catch history
into one ML-ready feature matrix per species.

Output: data/processed/{species_id}_features.csv
Columns:
  lat_grid, lon_grid, year, month, season,
  thetao_mean, so_mean, chl_mean, ph_mean, phyc_mean,
  sst_anomaly, log_chl_mean, productivity_idx,
  depth (from GEBCO bathymetry),
  catch_tonnes (from CMFRI DB),
  presence (1 = occurrence record exists)

Usage:
    python pipeline/03_build_feature_grid.py
"""
import sys
from pathlib import Path

import pandas as pd
import numpy as np
import sqlite3

sys.path.insert(0, str(Path(__file__).parent.parent))
from config.settings import (
    LAT_MIN, LAT_MAX, LON_MIN, LON_MAX,
    GRID_RES, OCC_DIR, SAT_DIR, PROC_DIR, CMFRI_DB
)
from config.species_config import TARGET_SPECIES


# ─────────────────────────────────────────────────────────────────────────────
# Build the base 0.1° grid once
# ─────────────────────────────────────────────────────────────────────────────
def build_base_grid() -> pd.DataFrame:
    lats = np.arange(LAT_MIN + GRID_RES / 2, LAT_MAX, GRID_RES).round(3)
    lons = np.arange(LON_MIN + GRID_RES / 2, LON_MAX, GRID_RES).round(3)
    grid = pd.MultiIndex.from_product([lats, lons], names=["lat_grid", "lon_grid"])
    return pd.DataFrame(index=grid).reset_index()


# ─────────────────────────────────────────────────────────────────────────────
# Load Bio-Oracle merged env grid
# ─────────────────────────────────────────────────────────────────────────────
def load_env_grid() -> pd.DataFrame:
    env_path = SAT_DIR / "bio_oracle_merged.csv"
    if not env_path.exists():
        print(f"  WARNING: {env_path} not found. Run 02_fetch_satellite.py first.")
        return pd.DataFrame()

    df = pd.read_csv(env_path)

    # Step 1 — resolve lat/lon column names regardless of what Bio-Oracle wrote
    # The merged CSV may have: latitude/longitude, lat_grid/lon_grid, or BOTH
    cols = df.columns.tolist()
    # Prefer lat_grid/lon_grid if present, else use latitude/longitude
    if "lat_grid" in cols and "lon_grid" in cols:
        lat_col, lon_col = "lat_grid", "lon_grid"
        # Drop any raw latitude/longitude columns to avoid duplicates
        df = df.drop(columns=["latitude", "longitude"], errors="ignore")
    else:
        lat_col, lon_col = "latitude", "longitude"
        df = df.rename(columns={"latitude": "lat_grid", "longitude": "lon_grid"})
        lat_col, lon_col = "lat_grid", "lon_grid"

    # Step 2 — drop anything that is not needed
    df = df.drop(columns=["time"], errors="ignore")

    # Step 3 — remove any remaining duplicate column names
    df = df.loc[:, ~df.columns.duplicated(keep="first")]

    # Step 4 — snap Bio-Oracle 0.05 deg grid to our 0.1 deg working grid
    df["lat_grid"] = np.round(
        np.floor(df["lat_grid"].astype(float) / GRID_RES) * GRID_RES + GRID_RES / 2, 3
    )
    df["lon_grid"] = np.round(
        np.floor(df["lon_grid"].astype(float) / GRID_RES) * GRID_RES + GRID_RES / 2, 3
    )

    # Step 5 — group: multiple 0.05 deg cells -> one 0.1 deg cell, average values
    env_cols = [c for c in df.columns if c not in ("lat_grid", "lon_grid")]
    df = df.groupby(["lat_grid", "lon_grid"], as_index=False)[env_cols].mean()

    print(f"  Env grid after 0.1 deg snap: {len(df):,} cells")
    return df


# ─────────────────────────────────────────────────────────────────────────────
# Load CMFRI catch data from ecofish_golden.db
# ─────────────────────────────────────────────────────────────────────────────
def load_cmfri_catch(scientific_name: str) -> pd.DataFrame:
    if not CMFRI_DB.exists():
        print(f"  WARNING: CMFRI DB not found at {CMFRI_DB}")
        return pd.DataFrame()
    conn = sqlite3.connect(CMFRI_DB)
    query = """
        SELECT year, catch_tonnes
        FROM cmfri_national_species
        WHERE scientific_name LIKE ?
    """
    genus = scientific_name.split()[0]
    df = pd.read_sql(query, conn, params=[f"%{genus}%"])
    conn.close()
    if df.empty:
        return pd.DataFrame()
    return df.groupby("year", as_index=False)["catch_tonnes"].sum()


# ─────────────────────────────────────────────────────────────────────────────
# Build features for one species
# ─────────────────────────────────────────────────────────────────────────────
def build_features(sp: dict, env_grid: pd.DataFrame, base_grid: pd.DataFrame) -> pd.DataFrame:
    sp_id   = sp["id"]
    sci_name = sp["scientific_name"]

    occ_path = OCC_DIR / f"{sp_id}_occurrences.csv"
    if not occ_path.exists():
        print(f"  SKIP {sp_id}: occurrence CSV not found. Run 01_fetch_occurrences.py first.")
        return pd.DataFrame()

    occ = pd.read_csv(occ_path)
    print(f"  {sp_id}: {len(occ):,} occurrences loaded")

    # Snap occurrences to grid
    occ["lat_grid"] = np.round(
        np.floor(occ["decimalLatitude"]  / GRID_RES) * GRID_RES + GRID_RES / 2, 3
    )
    occ["lon_grid"] = np.round(
        np.floor(occ["decimalLongitude"] / GRID_RES) * GRID_RES + GRID_RES / 2, 3
    )

    # Parse month/season
    occ["event_dt"] = pd.to_datetime(
        occ["eventDate"].astype(str).str[:10], errors="coerce"
    )
    occ["month"] = occ["event_dt"].dt.month
    season_map = {
        12: "Winter", 1: "Winter",  2: "Winter",
        3:  "Spring", 4: "Spring",  5: "Spring",
        6:  "Summer", 7: "Summer",  8: "Summer",
        9:  "Monsoon",10: "Monsoon",11: "Monsoon",
    }
    occ["season"] = occ["month"].map(season_map)

    # Aggregate occurrences to grid cells (count per cell-year)
    occ_agg = (
        occ.dropna(subset=["lat_grid", "lon_grid", "year"])
           .groupby(["lat_grid", "lon_grid", "year", "month", "season"])
           .size()
           .reset_index(name="occurrence_count")
    )
    occ_agg["presence"] = 1

    # Start with base grid, merge env
    if not env_grid.empty:
        feat = pd.merge(base_grid, env_grid, on=["lat_grid", "lon_grid"], how="left")
    else:
        feat = base_grid.copy()

    # Cross with occurrence years
    years = list(range(2005, 2026))
    feat_years = pd.concat(
        [feat.assign(year=y) for y in years], ignore_index=True
    )

    # Merge occurrence presence/absence
    feat_years = pd.merge(
        feat_years, occ_agg, on=["lat_grid", "lon_grid", "year"], how="left"
    )
    feat_years["presence"] = feat_years["presence"].fillna(0).astype(int)

    # Merge CMFRI catch (yearly, national) as an extra feature
    catch = load_cmfri_catch(sci_name)
    if not catch.empty:
        feat_years = pd.merge(feat_years, catch, on="year", how="left")
        feat_years["catch_tonnes"] = feat_years["catch_tonnes"].fillna(0)
    else:
        feat_years["catch_tonnes"] = 0.0

    # ── Feature engineering (from your notebook Steps 12-14) ──────────────
    if "thetao_mean" in feat_years.columns:
        area_mean_sst = feat_years["thetao_mean"].mean()
        feat_years["sst_anomaly"] = feat_years["thetao_mean"] - area_mean_sst

    if "chl_mean" in feat_years.columns:
        feat_years["log_chl_mean"] = np.log1p(feat_years["chl_mean"].clip(lower=0))

    if "chl_mean" in feat_years.columns and "phyc_mean" in feat_years.columns:
        feat_years["productivity_idx"] = (
            feat_years["chl_mean"].clip(lower=0) *
            feat_years["phyc_mean"].clip(lower=0)
        )

    # Monsoon flag (June–September)
    if "month" in feat_years.columns:
        feat_years["monsoon_flag"] = feat_years["month"].between(6, 9).astype(int)
    else:
        feat_years["monsoon_flag"] = 0

    # Lat zone
    feat_years["lat_zone"] = pd.cut(
        feat_years["lat_grid"],
        bins=[5, 12, 20, 28, 37],
        labels=[0, 1, 2, 3]
    ).astype("float32")

    # Distance from coast (rough — lat from midpoint of India)
    feat_years["dist_from_coast"] = np.abs(feat_years["lon_grid"] - 77.0)

    print(f"  {sp_id}: feature matrix {feat_years.shape}")
    return feat_years


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────
def main():
    print(f"\nBuilding feature grids → {PROC_DIR}/\n")

    base_grid = build_base_grid()
    print(f"Base grid: {len(base_grid):,} cells at {GRID_RES}°")

    env_grid = load_env_grid()
    if not env_grid.empty:
        print(f"Env grid loaded: {env_grid.shape}")
    else:
        print("Env grid missing — run 02_fetch_satellite.py first for full features")

    for sp in TARGET_SPECIES:
        out_path = PROC_DIR / f"{sp['id']}_features.csv"
        if out_path.exists():
            df = pd.read_csv(out_path, nrows=1)
            print(f"SKIP {sp['id']}: feature CSV exists ({out_path.name})")
            continue

        df = build_features(sp, env_grid, base_grid)
        if not df.empty:
            df.to_csv(out_path, index=False)
            print(f"  Saved → {out_path.name}  ({len(df):,} rows × {df.shape[1]} cols)\n")

    print("Done.")


if __name__ == "__main__":
    main()