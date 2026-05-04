"""
pipeline/05_run_inference.py
Runs all 15 trained models on today's (or a given date's) environmental grid,
produces a weighted ensemble PFZ probability raster, and exports:
  - data/tiles/pfz_{date}.geojson        — zone polygons
  - data/tiles/pfz_nodes_{date}.json     — per-node advisory (1223 nodes)
  - data/tiles/pfz_{date}_raster.csv     — raw probability grid

Usage:
    python pipeline/05_run_inference.py                  # today
    python pipeline/05_run_inference.py --date 2025-04-01
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import numpy as np
import joblib

sys.path.insert(0, str(Path(__file__).parent.parent))
from config.settings import (
    LAT_MIN, LAT_MAX, LON_MIN, LON_MAX,
    GRID_RES, SAT_DIR, MODELS_DIR, TILES_DIR, PROC_DIR,
    PFZ_THRESHOLD
)
from config.species_config import TARGET_SPECIES, SPECIES_BY_ID


FEATURE_COLS = [
    "lat_grid", "lon_grid",
    "thetao_mean", "so_mean", "chl_mean", "ph_mean", "phyc_mean",
    "sst_anomaly", "log_chl_mean", "productivity_idx",
    "monsoon_flag", "lat_zone", "dist_from_coast",
    "catch_tonnes",
]


# ─────────────────────────────────────────────────────────────────────────────
# Build inference grid for target date
# ─────────────────────────────────────────────────────────────────────────────
def build_inference_grid(target_date: date) -> pd.DataFrame:
    """
    Load static Bio-Oracle baseline + optionally overlay CMEMS daily SST.
    Returns one row per grid cell with all FEATURE_COLS present.
    """
    env_path = SAT_DIR / "bio_oracle_merged.csv"
    if env_path.exists():
        grid = pd.read_csv(env_path)
        grid = grid.rename(columns={"latitude": "lat_grid", "longitude": "lon_grid"})
        grid = grid.drop(columns=["time"], errors="ignore")
    else:
        # Fallback: empty grid filled with zeros
        print("  WARNING: Bio-Oracle grid missing — using empty grid")
        lats = np.arange(LAT_MIN + GRID_RES / 2, LAT_MAX, GRID_RES).round(3)
        lons = np.arange(LON_MIN + GRID_RES / 2, LON_MAX, GRID_RES).round(3)
        grid = pd.DataFrame(
            [(lat, lon) for lat in lats for lon in lons],
            columns=["lat_grid", "lon_grid"]
        )

    # Try to overlay CMEMS daily SST for the target date
    cmems_files = sorted(SAT_DIR.glob(f"cmems_sst_*_{target_date}.csv"))
    if cmems_files:
        sst_daily = pd.read_csv(cmems_files[-1])
        sst_daily = sst_daily[["lat_grid", "lon_grid", "sst_daily"]].dropna()
        grid = pd.merge(grid, sst_daily, on=["lat_grid", "lon_grid"], how="left")
        mask = grid["sst_daily"].notna()
        grid.loc[mask, "thetao_mean"] = grid.loc[mask, "sst_daily"]
        grid = grid.drop(columns=["sst_daily"])
        print(f"  Overlaid CMEMS daily SST for {target_date} on {mask.sum():,} cells")

    # Derived features
    if "thetao_mean" in grid.columns:
        grid["sst_anomaly"] = grid["thetao_mean"] - grid["thetao_mean"].mean()
    if "chl_mean" in grid.columns:
        grid["log_chl_mean"] = np.log1p(grid["chl_mean"].clip(lower=0))
    if "chl_mean" in grid.columns and "phyc_mean" in grid.columns:
        grid["productivity_idx"] = (
            grid["chl_mean"].clip(lower=0) * grid["phyc_mean"].clip(lower=0)
        )

    m = target_date.month
    grid["monsoon_flag"] = 1 if 6 <= m <= 9 else 0
    grid["lat_zone"] = pd.cut(
        grid["lat_grid"], bins=[5, 12, 20, 28, 37], labels=[0, 1, 2, 3]
    ).astype("float32")
    grid["dist_from_coast"] = np.abs(grid["lon_grid"] - 77.0)
    grid["catch_tonnes"] = 0.0

    # Fill any missing feature columns with 0
    for c in FEATURE_COLS:
        if c not in grid.columns:
            grid[c] = 0.0

    return grid


# ─────────────────────────────────────────────────────────────────────────────
# Run per-species prediction
# ─────────────────────────────────────────────────────────────────────────────
def run_all_species(grid: pd.DataFrame) -> pd.DataFrame:
    prob_cols = []
    X = grid[FEATURE_COLS].fillna(0).values

    for sp in TARGET_SPECIES:
        model_path = MODELS_DIR / f"{sp['id']}_model.pkl"
        if not model_path.exists():
            print(f"  SKIP {sp['id']}: model not trained yet")
            grid[f"prob_{sp['id']}"] = 0.0
        else:
            model = joblib.load(model_path)
            probs = model.predict_proba(X)[:, 1]

            # Apply species SST tolerance filter
            sst_lo, sst_hi = sp["sst_range"]
            if "thetao_mean" in grid.columns:
                outside_sst = ~grid["thetao_mean"].between(sst_lo, sst_hi)
                probs[outside_sst.values] *= 0.2   # penalise, not zero

            grid[f"prob_{sp['id']}"] = probs
            print(f"  {sp['id']}: mean prob={probs.mean():.3f}, max={probs.max():.3f}")

        prob_cols.append(f"prob_{sp['id']}")

    # Weighted ensemble using importance_weight from species config
    weights = np.array([sp["importance_weight"] for sp in TARGET_SPECIES])
    weights /= weights.sum()

    prob_matrix = grid[prob_cols].fillna(0).values
    grid["pfz_probability"] = prob_matrix @ weights
    grid["pfz_zone"]        = (grid["pfz_probability"] >= PFZ_THRESHOLD).astype(int)

    # Dominant species at each cell
    if prob_cols:
        grid["dominant_species"] = grid[prob_cols].idxmax(axis=1).str.replace("prob_", "")

    return grid


# ─────────────────────────────────────────────────────────────────────────────
# Export GeoJSON zones
# ─────────────────────────────────────────────────────────────────────────────
def export_geojson(grid: pd.DataFrame, target_date: date) -> Path:
    pfz_cells = grid[grid["pfz_zone"] == 1].copy()
    features  = []
    half = GRID_RES / 2

    for _, row in pfz_cells.iterrows():
        lat, lon = row["lat_grid"], row["lon_grid"]
        coords = [[
            [lon - half, lat - half], [lon + half, lat - half],
            [lon + half, lat + half], [lon - half, lat + half],
            [lon - half, lat - half],
        ]]
        props = {
            "pfz_probability":  round(float(row["pfz_probability"]), 3),
            "dominant_species": row.get("dominant_species", ""),
            "date":             str(target_date),
        }
        # Per-species probabilities
        for sp in TARGET_SPECIES:
            k = f"prob_{sp['id']}"
            if k in row:
                props[f"prob_{sp['id']}"] = round(float(row[k]), 3)

        features.append({
            "type": "Feature",
            "geometry":   {"type": "Polygon", "coordinates": coords},
            "properties": props,
        })

    geojson = {"type": "FeatureCollection", "features": features}
    out = TILES_DIR / f"pfz_{target_date}.geojson"
    with open(out, "w") as f:
        json.dump(geojson, f)
    print(f"  GeoJSON: {len(features)} PFZ cells → {out.name}")
    return out


# ─────────────────────────────────────────────────────────────────────────────
# Load INCOIS node coordinates and generate node advisories
# ─────────────────────────────────────────────────────────────────────────────
def export_node_advisories(grid: pd.DataFrame, target_date: date) -> Path:
    nodes_path = TILES_DIR / "incois_nodes.csv"
    if not nodes_path.exists():
        print(f"  Node file not found at {nodes_path}")
        print(f"  Run: python scripts/seed_incois_nodes.py  to download node coordinates")
        return None

    nodes = pd.read_csv(nodes_path)  # columns: node_id, lat, lon, district, state

    # Snap each node to nearest grid cell
    half = GRID_RES / 2
    nodes["lat_grid"] = np.round(
        np.floor(nodes["lat"] / GRID_RES) * GRID_RES + GRID_RES / 2, 3
    )
    nodes["lon_grid"] = np.round(
        np.floor(nodes["lon"] / GRID_RES) * GRID_RES + GRID_RES / 2, 3
    )

    keep_cols = ["lat_grid", "lon_grid", "pfz_probability", "pfz_zone",
                 "dominant_species"] + [f"prob_{sp['id']}" for sp in TARGET_SPECIES]
    keep_cols = [c for c in keep_cols if c in grid.columns]

    advisories = pd.merge(nodes, grid[keep_cols], on=["lat_grid", "lon_grid"], how="left")
    advisories["date"] = str(target_date)
    advisories["pfz_zone"] = advisories["pfz_zone"].fillna(0).astype(int)

    out = TILES_DIR / f"pfz_nodes_{target_date}.json"
    advisories.to_json(out, orient="records", indent=2)
    pfz_count = advisories["pfz_zone"].sum()
    print(f"  Node advisories: {pfz_count}/{len(advisories)} nodes in PFZ → {out.name}")
    return out


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=str(date.today()),
                        help="Date to run inference for (YYYY-MM-DD)")
    args = parser.parse_args()
    target_date = date.fromisoformat(args.date)

    print(f"\nPFZ Inference for {target_date}\n")

    grid = build_inference_grid(target_date)
    print(f"Inference grid: {len(grid):,} cells\n")

    grid = run_all_species(grid)

    # Save raw probability raster
    raster_out = TILES_DIR / f"pfz_{target_date}_raster.csv"
    grid[["lat_grid", "lon_grid", "pfz_probability", "pfz_zone",
          "dominant_species"]].to_csv(raster_out, index=False)
    print(f"\nRaster saved → {raster_out.name}")

    export_geojson(grid, target_date)
    export_node_advisories(grid, target_date)

    pfz_total = grid["pfz_zone"].sum()
    pfz_pct   = pfz_total / len(grid) * 100
    print(f"\nSummary: {pfz_total:,} of {len(grid):,} cells ({pfz_pct:.1f}%) classified as PFZ")
    print("Done.")


if __name__ == "__main__":
    main()
