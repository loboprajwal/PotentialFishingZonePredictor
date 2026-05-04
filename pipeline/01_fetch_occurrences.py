"""
pipeline/01_fetch_occurrences.py
Extends your marine_species_range_shift.ipynb into a batch CLI script.
Fetches OBIS + GBIF + iNaturalist for all 15 species and saves per-species CSVs.

Usage:
    python pipeline/01_fetch_occurrences.py                   # all 15 species
    python pipeline/01_fetch_occurrences.py --species indian_mackerel
    python pipeline/01_fetch_occurrences.py --species indian_mackerel oil_sardine
"""
import argparse
import sys
import time
from pathlib import Path

import pandas as pd
import numpy as np
import requests
from pygbif import occurrences as gbif

# ── project imports ───────────────────────────────────────────────────────────
sys.path.insert(0, str(Path(__file__).parent.parent))
from config.settings import (
    LAT_MIN, LAT_MAX, LON_MIN, LON_MAX,
    INDIA_WKT, YEAR_START, YEAR_END, OCC_DIR
)
from config.species_config import TARGET_SPECIES, SPECIES_BY_ID


# ─────────────────────────────────────────────────────────────────────────────
# WoRMS AphiaID lookup  (same as your notebook)
# ─────────────────────────────────────────────────────────────────────────────
def get_aphia_id(species_name: str) -> int | None:
    name_enc = species_name.strip().replace(" ", "%20")
    url = f"https://www.marinespecies.org/rest/AphiaIDByName/{name_enc}"
    r = requests.get(url, params={"marine_only": "true"}, timeout=30)
    if r.status_code == 200 and r.text.strip() not in ("null", "-1", ""):
        return int(r.text.strip())
    url2 = f"https://www.marinespecies.org/rest/AphiaRecordsByName/{name_enc}"
    r2 = requests.get(url2, params={"like": "false", "marine_only": "true"}, timeout=30)
    if r2.status_code == 200:
        recs = r2.json()
        if recs and isinstance(recs, list):
            for rec in recs:
                if rec.get("status") == "accepted":
                    return rec["AphiaID"]
            return recs[0]["AphiaID"]
    return None


def parse_year(date_series: pd.Series) -> pd.Series:
    return pd.to_datetime(
        date_series.astype(str).str[:10],
        format="%Y-%m-%d", errors="coerce"
    ).dt.year


# ─────────────────────────────────────────────────────────────────────────────
# OBIS  (direct REST — your notebook's approach)
# ─────────────────────────────────────────────────────────────────────────────
def fetch_obis(species_name: str, aphia_id: int,
               max_records: int = 50_000, size: int = 5_000) -> pd.DataFrame:
    BASE = "https://api.obis.org/v3/occurrence"
    total = requests.get(
        BASE, params={"taxonid": aphia_id, "geometry": INDIA_WKT, "size": 1},
        timeout=30
    ).json().get("total", 0)
    print(f"   OBIS: {total:,} records available")
    if total == 0:
        return pd.DataFrame()

    batches, offset = [], 0
    while sum(len(b) for b in batches) < min(max_records, total):
        r = requests.get(BASE, params={
            "taxonid": aphia_id, "geometry": INDIA_WKT,
            "size": size, "offset": offset
        }, timeout=60)
        r.raise_for_status()
        results = r.json().get("results", [])
        if not results:
            break
        batches.append(pd.DataFrame(results))
        print(f"   OBIS offset={offset}: +{len(results)}")
        if len(results) < size:
            break
        offset += size
        time.sleep(0.3)

    if not batches:
        return pd.DataFrame()

    df = pd.concat(batches, ignore_index=True)
    genus = species_name.split()[0]
    if "scientificName" in df.columns:
        df = df[df["scientificName"].str.contains(genus, case=False, na=False)]

    keep = [c for c in [
        "decimalLatitude", "decimalLongitude", "scientificName",
        "eventDate", "basisOfRecord", "depth", "institutionCode",
    ] if c in df.columns]
    df = df[keep].copy()
    df["year"]   = parse_year(df["eventDate"])
    df["source"] = "OBIS"
    return df[df["year"].between(YEAR_START, YEAR_END, inclusive="both")]


# ─────────────────────────────────────────────────────────────────────────────
# GBIF  (pygbif — your notebook's approach)
# ─────────────────────────────────────────────────────────────────────────────
def fetch_gbif(species_name: str) -> pd.DataFrame:
    records, offset, limit = [], 0, 300
    while True:
        res = gbif.search(
            scientificName=species_name,
            geometry=INDIA_WKT,
            year=f"{YEAR_START},{YEAR_END}",
            limit=limit, offset=offset, hasCoordinate=True,
        )
        batch = res.get("results", [])
        records.extend(batch)
        print(f"   GBIF offset={offset}: +{len(batch)}")
        if res.get("endOfRecords", True) or len(batch) < limit:
            break
        offset += limit
        time.sleep(0.5)

    if not records:
        return pd.DataFrame()

    df = pd.DataFrame(records)
    df = df.dropna(subset=["decimalLatitude", "decimalLongitude"])
    keep = [c for c in [
        "decimalLatitude", "decimalLongitude", "scientificName",
        "eventDate", "basisOfRecord", "depth",
    ] if c in df.columns]
    df = df[keep].copy()
    df["year"]   = parse_year(df.get("eventDate", pd.Series(dtype=str)))
    df["source"] = "GBIF"
    return df[df["year"].between(YEAR_START, YEAR_END, inclusive="both")]


# ─────────────────────────────────────────────────────────────────────────────
# iNaturalist  (your notebook's approach)
# ─────────────────────────────────────────────────────────────────────────────
def fetch_inat(species_name: str) -> pd.DataFrame:
    records, page, per_page = [], 1, 200
    while True:
        r = requests.get(
            "https://api.inaturalist.org/v1/observations",
            params={
                "taxon_name": species_name, "geo": "true",
                "quality_grade": "research",
                "swlat": LAT_MIN, "swlng": LON_MIN,
                "nelat": LAT_MAX, "nelng": LON_MAX,
                "d1": f"{YEAR_START}-01-01", "d2": f"{YEAR_END}-12-31",
                "per_page": per_page, "page": page,
            }, timeout=30,
        )
        data = r.json()
        results = data.get("results", [])
        if not results:
            break
        for obs in results:
            loc = obs.get("location", "")
            if loc and "," in loc:
                lat, lon = map(float, loc.split(","))
                records.append({
                    "decimalLatitude":  lat, "decimalLongitude": lon,
                    "scientificName":   obs.get("taxon", {}).get("name", species_name),
                    "eventDate":        obs.get("observed_on", ""),
                    "basisOfRecord":    "HUMAN_OBSERVATION",
                    "source":           "iNaturalist",
                })
        print(f"   iNat page={page}: +{len(results)}")
        if len(records) >= data.get("total_results", 0) or len(results) < per_page:
            break
        page += 1
        time.sleep(0.3)

    if not records:
        return pd.DataFrame()
    df = pd.DataFrame(records)
    df["year"] = parse_year(df["eventDate"])
    return df[df["year"].between(YEAR_START, YEAR_END, inclusive="both")]


# ─────────────────────────────────────────────────────────────────────────────
# Combine all sources
# ─────────────────────────────────────────────────────────────────────────────
def fetch_species(sp: dict) -> pd.DataFrame:
    name = sp["scientific_name"]
    print(f"\n{'='*60}")
    print(f"Fetching: {name}  ({sp['common_name']})")
    print(f"{'='*60}")

    # Resolve AphiaID if not cached
    aphia_id = sp.get("aphia_id")
    if not aphia_id:
        print("  Looking up AphiaID from WoRMS...")
        aphia_id = get_aphia_id(name)
        if aphia_id:
            print(f"  AphiaID: {aphia_id}")
        else:
            print("  WARNING: AphiaID not found. OBIS fetch will be skipped.")

    frames = []

    # OBIS
    if aphia_id:
        try:
            df = fetch_obis(name, aphia_id)
            if not df.empty:
                frames.append(df)
                print(f"  OBIS total: {len(df):,}")
        except Exception as e:
            print(f"  OBIS error: {e}")

    # GBIF
    try:
        df = fetch_gbif(name)
        if not df.empty:
            frames.append(df)
            print(f"  GBIF total: {len(df):,}")
    except Exception as e:
        print(f"  GBIF error: {e}")

    # iNaturalist
    try:
        df = fetch_inat(name)
        if not df.empty:
            frames.append(df)
            print(f"  iNat total: {len(df):,}")
    except Exception as e:
        print(f"  iNat error: {e}")

    if not frames:
        print("  No records from any source.")
        return pd.DataFrame()

    combined = pd.concat(frames, ignore_index=True)

    # Clip to study area
    combined = combined[
        combined["decimalLatitude"].between(LAT_MIN, LAT_MAX) &
        combined["decimalLongitude"].between(LON_MIN, LON_MAX)
    ]

    # Deduplicate on 4-decimal rounded lat/lon + year + source
    combined["_lat_r"] = combined["decimalLatitude"].round(4)
    combined["_lon_r"] = combined["decimalLongitude"].round(4)
    before = len(combined)
    combined = combined.drop_duplicates(
        subset=["_lat_r", "_lon_r", "year", "source"]
    ).drop(columns=["_lat_r", "_lon_r"]).reset_index(drop=True)
    print(f"\n  Final: {len(combined):,} records ({before - len(combined):,} duplicates removed)")

    # Tag with species id
    combined["species_id"] = sp["id"]
    combined["aphia_id"]   = aphia_id
    return combined


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="Fetch occurrence data for PFZ species")
    parser.add_argument("--species", nargs="*", help="Species IDs to fetch (default: all)")
    args = parser.parse_args()

    if args.species:
        species_list = [SPECIES_BY_ID[s] for s in args.species if s in SPECIES_BY_ID]
        missing = [s for s in args.species if s not in SPECIES_BY_ID]
        if missing:
            print(f"Unknown species IDs: {missing}")
            print(f"Valid IDs: {list(SPECIES_BY_ID.keys())}")
    else:
        species_list = TARGET_SPECIES

    print(f"\nFetching {len(species_list)} species into {OCC_DIR}/\n")

    for sp in species_list:
        out_path = OCC_DIR / f"{sp['id']}_occurrences.csv"

        # Skip if already fetched (re-run safe)
        if out_path.exists():
            existing = pd.read_csv(out_path)
            print(f"SKIP {sp['id']}: {len(existing):,} records already in {out_path.name}")
            continue

        df = fetch_species(sp)
        if not df.empty:
            df.to_csv(out_path, index=False)
            print(f"  Saved → {out_path.name}  ({len(df):,} rows)")

    print("\nDone. All occurrence files in data/raw/occurrences/")


if __name__ == "__main__":
    main()
