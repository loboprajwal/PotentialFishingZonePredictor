"""
pipeline/02_fetch_satellite.py
Fetches environmental rasters for the Indian Ocean study area:
  - Bio-Oracle v3  : SST, Salinity, Chl-a, pH, Phytoplankton (baseline climatology)
  - CMEMS          : Near-real-time SST + Chl (daily, last 90 days)

Bio-Oracle is FREE, no login needed (extends your notebook Step 3).
CMEMS requires free registration at https://marine.copernicus.eu

Usage:
    python pipeline/02_fetch_satellite.py --source bio-oracle
    python pipeline/02_fetch_satellite.py --source cmems --days 30
    python pipeline/02_fetch_satellite.py --source all
"""
import argparse
import sys
from pathlib import Path
from datetime import date, timedelta
from io import StringIO

import pandas as pd
import numpy as np
import requests

sys.path.insert(0, str(Path(__file__).parent.parent))
from config.settings import (
    LAT_MIN, LAT_MAX, LON_MIN, LON_MAX,
    GRID_RES, SAT_DIR, CMEMS_USER, CMEMS_PWD
)


# ─────────────────────────────────────────────────────────────────────────────
# Bio-Oracle (your existing notebook Step 3, refactored)
# ─────────────────────────────────────────────────────────────────────────────
BIO_ORACLE_BASE = "https://erddap.bio-oracle.org/erddap/griddap"

BIO_ORACLE_DATASETS = {
    "temperature":   {"id": "thetao_baseline_2000_2019_depthsurf", "var": "thetao_mean"},
    "salinity":      {"id": "so_baseline_2000_2019_depthsurf",     "var": "so_mean"},
    "chlorophyll":   {"id": "chl_baseline_2000_2018_depthsurf",    "var": "chl_mean"},
    "ph":            {"id": "ph_baseline_2000_2018_depthsurf",     "var": "ph_mean"},
    "phyto_carbon":  {"id": "phyc_baseline_2000_2020_depthsurf",   "var": "phyc_mean"},
}

ENV_TIME   = "2010-01-01T00:00:00Z"


def fetch_bio_oracle() -> pd.DataFrame:
    """
    Fetches all 5 Bio-Oracle layers and returns a merged DataFrame
    on (latitude, longitude). Saves individual CSVs + merged CSV.
    """
    time_idx  = f"[({ENV_TIME})]"
    lat_range = f"[({LAT_MIN}):({LAT_MAX})]"
    lon_range = f"[({LON_MIN}):({LON_MAX})]"

    merged = None
    for name, info in BIO_ORACLE_DATASETS.items():
        out_csv = SAT_DIR / f"bio_oracle_{name}.csv"
        if out_csv.exists():
            print(f"  SKIP Bio-Oracle {name} (already downloaded)")
            df_tmp = pd.read_csv(out_csv)
        else:
            url = (
                f"{BIO_ORACLE_BASE}/{info['id']}.csv"
                f"?{info['var']}{time_idx}{lat_range}{lon_range}"
            )
            print(f"  Fetching {name} from Bio-Oracle...")
            try:
                r = requests.get(url, timeout=300)
                r.raise_for_status()
                df_tmp = pd.read_csv(StringIO(r.text), skiprows=[1])
                df_tmp.to_csv(out_csv, index=False)
                print(f"    Saved {len(df_tmp):,} rows → {out_csv.name}")
            except Exception as e:
                print(f"    ERROR {name}: {e}")
                continue

        if merged is None:
            merged = df_tmp
        else:
            merged = pd.merge(
                merged, df_tmp,
                on=["latitude", "longitude", "time"], how="inner"
            )

    if merged is not None:
        # Snap to GRID_RES
        merged["lat_grid"] = np.round(
            np.floor(merged["latitude"]  / GRID_RES) * GRID_RES + GRID_RES / 2, 3
        )
        merged["lon_grid"] = np.round(
            np.floor(merged["longitude"] / GRID_RES) * GRID_RES + GRID_RES / 2, 3
        )
        out_merged = SAT_DIR / "bio_oracle_merged.csv"
        merged.to_csv(out_merged, index=False)
        print(f"\n  Bio-Oracle merged grid: {merged.shape} → {out_merged.name}")
    return merged


# ─────────────────────────────────────────────────────────────────────────────
# CMEMS — near-real-time SST and Chl-a
# ─────────────────────────────────────────────────────────────────────────────
def fetch_cmems_daily(days_back: int = 30) -> pd.DataFrame:
    """
    Downloads daily SST + Chl-a from CMEMS for the last N days.
    Requires: pip install copernicusmarine
    And: copernicusmarine login  (run once, stores token)
    
    Products used:
      SST : METOFFICE-GLO-SST-L4-REP-OBS-SST  (analysed_sst)
      Chl : GLOBAL_MULTIYEAR_BGC_001_033        (CHL)
    """
    try:
        import copernicusmarine as cm
    except ImportError:
        print("  CMEMS: copernicusmarine not installed.")
        print("  Run: pip install copernicusmarine && copernicusmarine login")
        return pd.DataFrame()

    end_date   = date.today()
    start_date = end_date - timedelta(days=days_back)

    print(f"  Fetching CMEMS SST {start_date} → {end_date}...")

    out_nc = SAT_DIR / f"cmems_sst_{start_date}_{end_date}.nc"
    if not out_nc.exists():
        try:
            cm.subset(
                dataset_id="METOFFICE-GLO-SST-L4-REP-OBS-SST",
                variables=["analysed_sst"],
                minimum_latitude=LAT_MIN,  maximum_latitude=LAT_MAX,
                minimum_longitude=LON_MIN, maximum_longitude=LON_MAX,
                start_datetime=str(start_date), end_datetime=str(end_date),
                output_filename=str(out_nc),
                username=CMEMS_USER, password=CMEMS_PWD,
            )
            print(f"    Saved → {out_nc.name}")
        except Exception as e:
            print(f"    CMEMS SST error: {e}")
            print("    Make sure you ran: copernicusmarine login")
            return pd.DataFrame()

    # Convert NetCDF → tidy DataFrame
    try:
        import xarray as xr
        ds = xr.open_dataset(out_nc)
        df = ds["analysed_sst"].to_dataframe().reset_index()
        df = df.rename(columns={"analysed_sst": "sst_daily", "lat": "latitude", "lon": "longitude"})
        df["lat_grid"] = np.round(
            np.floor(df["latitude"]  / GRID_RES) * GRID_RES + GRID_RES / 2, 3
        )
        df["lon_grid"] = np.round(
            np.floor(df["longitude"] / GRID_RES) * GRID_RES + GRID_RES / 2, 3
        )
        out_csv = SAT_DIR / f"cmems_sst_{start_date}_{end_date}.csv"
        df.to_csv(out_csv, index=False)
        print(f"    Converted to CSV: {out_csv.name}")
        return df
    except Exception as e:
        print(f"    NetCDF parse error: {e}")
        return pd.DataFrame()


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="Fetch satellite environmental data")
    parser.add_argument("--source", choices=["bio-oracle", "cmems", "all"],
                        default="bio-oracle")
    parser.add_argument("--days", type=int, default=30,
                        help="Days back for CMEMS real-time data")
    args = parser.parse_args()

    print(f"\nSatellite data → {SAT_DIR}/\n")

    if args.source in ("bio-oracle", "all"):
        print("── Bio-Oracle (baseline climatology) ──")
        fetch_bio_oracle()

    if args.source in ("cmems", "all"):
        print("\n── CMEMS (near-real-time) ──")
        if not CMEMS_USER:
            print("  Set CMEMS_USER and CMEMS_PWD in config/.env first")
            print("  Register free at: https://marine.copernicus.eu")
        else:
            fetch_cmems_daily(args.days)

    print("\nDone.")


if __name__ == "__main__":
    main()
