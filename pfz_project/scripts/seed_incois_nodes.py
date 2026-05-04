"""
scripts/seed_incois_nodes.py
Downloads/generates the 1223 INCOIS coastal node coordinates.

INCOIS publishes node positions at:
  https://www.incois.gov.in/MarineFisheries/PfzWebGis

Since their data isn't in a direct downloadable file, this script:
1. Tries to fetch from INCOIS GeoServer WFS (if accessible)
2. Falls back to generating approximate nodes along the Indian coastline
   at ~30km spacing — close enough to start, refine with actual INCOIS data later.

Output: data/tiles/incois_nodes.csv
  columns: node_id, lat, lon, district, state, coast_side
"""
import sys
from pathlib import Path

import pandas as pd
import numpy as np
import requests

sys.path.insert(0, str(Path(__file__).parent.parent))
from config.settings import TILES_DIR


# Approximate Indian coastline waypoints (lat, lon, state, coast_side)
COAST_WAYPOINTS = [
    # West coast (Gujarat → Kerala)
    (23.2,  68.4, "Gujarat",      "West"),
    (22.5,  69.1, "Gujarat",      "West"),
    (21.6,  69.8, "Gujarat",      "West"),
    (20.9,  70.4, "Gujarat",      "West"),
    (20.1,  71.0, "Gujarat",      "West"),
    (19.2,  72.8, "Maharashtra",  "West"),
    (18.5,  72.9, "Maharashtra",  "West"),
    (17.3,  73.2, "Maharashtra",  "West"),
    (16.5,  73.6, "Goa",          "West"),
    (15.5,  73.8, "Karnataka",    "West"),
    (14.8,  74.1, "Karnataka",    "West"),
    (13.3,  74.7, "Karnataka",    "West"),
    (12.5,  75.0, "Kerala",       "West"),
    (11.9,  75.3, "Kerala",       "West"),
    (11.2,  75.8, "Kerala",       "West"),
    (10.5,  76.2, "Kerala",       "West"),
    (9.5,   76.3, "Kerala",       "West"),
    (8.5,   76.9, "Kerala",       "West"),
    (8.1,   77.3, "Tamil Nadu",   "South"),
    # South tip
    (7.9,   77.6, "Tamil Nadu",   "South"),
    (8.1,   77.9, "Tamil Nadu",   "South"),
    # East coast (Tamil Nadu → West Bengal)
    (8.7,   78.1, "Tamil Nadu",   "East"),
    (9.3,   79.3, "Tamil Nadu",   "East"),
    (10.3,  79.8, "Tamil Nadu",   "East"),
    (11.0,  79.8, "Tamil Nadu",   "East"),
    (11.9,  79.9, "Tamil Nadu",   "East"),
    (12.6,  80.2, "Tamil Nadu",   "East"),
    (13.4,  80.3, "Andhra Pradesh","East"),
    (14.3,  80.0, "Andhra Pradesh","East"),
    (15.5,  80.0, "Andhra Pradesh","East"),
    (16.3,  81.7, "Andhra Pradesh","East"),
    (17.1,  82.3, "Andhra Pradesh","East"),
    (17.8,  83.4, "Andhra Pradesh","East"),
    (18.3,  84.1, "Andhra Pradesh","East"),
    (19.3,  85.1, "Odisha",       "East"),
    (20.3,  86.7, "Odisha",       "East"),
    (20.9,  87.0, "Odisha",       "East"),
    (21.5,  87.5, "West Bengal",  "East"),
    (21.9,  88.0, "West Bengal",  "East"),
    (22.2,  88.6, "West Bengal",  "East"),
]


def interpolate_coast(waypoints, target_n=1223):
    """Interpolate evenly spaced nodes along the coastline."""
    rows = []
    for i in range(len(waypoints) - 1):
        lat1, lon1, state, side = waypoints[i]
        lat2, lon2, _, _        = waypoints[i + 1]
        # Rough segment length in km
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        dist_km = np.sqrt((dlat * 111) ** 2 + (dlon * 111 * np.cos(np.radians(lat1))) ** 2)
        n_seg = max(2, int(dist_km / 30))   # node every ~30 km
        for j in range(n_seg):
            t   = j / n_seg
            lat = lat1 + t * dlat
            lon = lon1 + t * dlon
            rows.append({"lat": round(lat, 4), "lon": round(lon, 4),
                          "state": state, "coast_side": side, "district": state})

    df = pd.DataFrame(rows).drop_duplicates(["lat", "lon"]).reset_index(drop=True)
    df["node_id"] = [f"NODE_{i+1:04d}" for i in range(len(df))]
    print(f"  Generated {len(df)} coastline nodes (target: {target_n})")
    return df


def try_incois_wfs() -> pd.DataFrame:
    """
    Attempt to fetch real INCOIS node positions from their GeoServer.
    Returns empty DataFrame if not accessible.
    """
    wfs_url = (
        "https://www.incois.gov.in/geoserver/pfz/ows"
        "?service=WFS&version=1.0.0&request=GetFeature"
        "&typeName=pfz:nodes&outputFormat=application/json"
    )
    try:
        r = requests.get(wfs_url, timeout=10)
        if r.status_code == 200 and "features" in r.text:
            import json
            data = r.json()
            rows = []
            for feat in data.get("features", []):
                coords = feat["geometry"]["coordinates"]
                props  = feat.get("properties", {})
                rows.append({
                    "node_id":    props.get("node_id", ""),
                    "lat":        coords[1],
                    "lon":        coords[0],
                    "district":   props.get("district", ""),
                    "state":      props.get("state", ""),
                    "coast_side": props.get("coast_side", ""),
                })
            if rows:
                print(f"  Fetched {len(rows)} real INCOIS nodes from WFS")
                return pd.DataFrame(rows)
    except Exception as e:
        print(f"  INCOIS WFS not accessible ({e}) — using generated nodes")
    return pd.DataFrame()


def main():
    out_path = TILES_DIR / "incois_nodes.csv"
    if out_path.exists():
        existing = pd.read_csv(out_path)
        print(f"Nodes already seeded: {len(existing)} nodes at {out_path}")
        return

    print("Seeding INCOIS coastal nodes...")

    df = try_incois_wfs()
    if df.empty:
        df = interpolate_coast(COAST_WAYPOINTS)

    df.to_csv(out_path, index=False)
    print(f"Saved {len(df)} nodes → {out_path}")
    print("\nNote: For production, replace with official INCOIS node coordinates.")
    print("Contact INCOIS data services: https://www.incois.gov.in/portal/contact.jsp")


if __name__ == "__main__":
    main()
