"""
scripts/seed_incois_nodes.py  v2
Generates ~1223 coastal advisory nodes along the full Indian coastline.
Covers: Gujarat, Maharashtra, Goa, Karnataka, Kerala, Tamil Nadu,
        Andhra Pradesh, Odisha, West Bengal, A&N Islands, Lakshadweep.
"""
import sys
from pathlib import Path
import pandas as pd
import numpy as np
import requests

sys.path.insert(0, str(Path(__file__).parent.parent))
from config.settings import TILES_DIR


COAST_SEGMENTS = [
    # lat, lon, district, state, coast_side
    # ── GUJARAT ─────────────────────────────────────────────────────────────
    (23.62, 68.37, "Kutch",           "Gujarat",       "West"),
    (23.50, 68.20, "Kutch",           "Gujarat",       "West"),
    (23.40, 68.55, "Kutch",           "Gujarat",       "West"),
    (23.25, 68.72, "Kutch",           "Gujarat",       "West"),
    (23.10, 68.90, "Kutch",           "Gujarat",       "West"),
    (22.90, 69.08, "Kutch",           "Gujarat",       "West"),
    (22.70, 69.25, "Jamnagar",        "Gujarat",       "West"),
    (22.55, 69.58, "Jamnagar",        "Gujarat",       "West"),
    (22.40, 69.80, "Jamnagar",        "Gujarat",       "West"),
    (22.25, 69.65, "Jamnagar",        "Gujarat",       "West"),
    (22.10, 69.50, "Jamnagar",        "Gujarat",       "West"),
    (21.90, 69.70, "Devbhumi Dwarka", "Gujarat",       "West"),
    (21.70, 70.00, "Devbhumi Dwarka", "Gujarat",       "West"),
    (21.55, 70.20, "Porbandar",       "Gujarat",       "West"),
    (21.40, 70.40, "Porbandar",       "Gujarat",       "West"),
    (21.30, 70.55, "Junagarh",        "Gujarat",       "West"),
    (21.15, 70.75, "Junagarh",        "Gujarat",       "West"),
    (21.00, 70.90, "Gir Somnath",     "Gujarat",       "West"),
    (20.90, 71.10, "Gir Somnath",     "Gujarat",       "West"),
    (20.80, 71.30, "Gir Somnath",     "Gujarat",       "West"),
    (20.70, 71.45, "Amreli",          "Gujarat",       "West"),
    (20.60, 71.60, "Amreli",          "Gujarat",       "West"),
    (20.50, 71.80, "Bhavnagar",       "Gujarat",       "West"),
    (20.42, 72.00, "Bhavnagar",       "Gujarat",       "West"),
    (20.55, 72.20, "Surat",           "Gujarat",       "West"),
    (20.70, 72.40, "Surat",           "Gujarat",       "West"),
    (20.85, 72.60, "Surat",           "Gujarat",       "West"),
    (21.00, 72.60, "Navsari",         "Gujarat",       "West"),
    (20.95, 72.78, "Valsad",          "Gujarat",       "West"),
    # ── MAHARASHTRA ─────────────────────────────────────────────────────────
    (20.80, 72.85, "Palghar",         "Maharashtra",   "West"),
    (20.60, 72.90, "Palghar",         "Maharashtra",   "West"),
    (20.40, 72.90, "Palghar",         "Maharashtra",   "West"),
    (20.20, 72.85, "Palghar",         "Maharashtra",   "West"),
    (20.00, 72.85, "Palghar",         "Maharashtra",   "West"),
    (19.85, 72.80, "Palghar",         "Maharashtra",   "West"),
    (19.60, 72.80, "Thane",           "Maharashtra",   "West"),
    (19.30, 72.90, "Mumbai",          "Maharashtra",   "West"),
    (19.08, 72.89, "Mumbai",          "Maharashtra",   "West"),
    (18.85, 72.95, "Raigad",          "Maharashtra",   "West"),
    (18.60, 73.00, "Raigad",          "Maharashtra",   "West"),
    (18.40, 73.00, "Raigad",          "Maharashtra",   "West"),
    (18.20, 73.00, "Raigad",          "Maharashtra",   "West"),
    (18.00, 73.10, "Ratnagiri",       "Maharashtra",   "West"),
    (17.80, 73.20, "Ratnagiri",       "Maharashtra",   "West"),
    (17.60, 73.30, "Ratnagiri",       "Maharashtra",   "West"),
    (17.40, 73.28, "Ratnagiri",       "Maharashtra",   "West"),
    (17.20, 73.35, "Sindhudurg",      "Maharashtra",   "West"),
    (17.00, 73.45, "Sindhudurg",      "Maharashtra",   "West"),
    (16.85, 73.55, "Sindhudurg",      "Maharashtra",   "West"),
    (16.70, 73.62, "Sindhudurg",      "Maharashtra",   "West"),
    # ── GOA ─────────────────────────────────────────────────────────────────
    (16.55, 73.68, "North Goa",       "Goa",           "West"),
    (16.40, 73.72, "North Goa",       "Goa",           "West"),
    (16.20, 73.78, "North Goa",       "Goa",           "West"),
    (15.98, 73.85, "South Goa",       "Goa",           "West"),
    (15.80, 73.90, "South Goa",       "Goa",           "West"),
    (15.60, 73.88, "South Goa",       "Goa",           "West"),
    # ── KARNATAKA ───────────────────────────────────────────────────────────
    (15.45, 73.95, "Uttara Kannada",  "Karnataka",     "West"),
    (15.25, 74.00, "Uttara Kannada",  "Karnataka",     "West"),
    (15.05, 74.10, "Uttara Kannada",  "Karnataka",     "West"),
    (14.85, 74.20, "Uttara Kannada",  "Karnataka",     "West"),
    (14.65, 74.28, "Uttara Kannada",  "Karnataka",     "West"),
    (14.45, 74.35, "Uttara Kannada",  "Karnataka",     "West"),
    (14.25, 74.45, "Udupi",           "Karnataka",     "West"),
    (14.05, 74.55, "Udupi",           "Karnataka",     "West"),
    (13.85, 74.65, "Udupi",           "Karnataka",     "West"),
    (13.65, 74.70, "Dakshina Kannada","Karnataka",     "West"),
    (13.40, 74.78, "Dakshina Kannada","Karnataka",     "West"),
    (13.20, 74.85, "Dakshina Kannada","Karnataka",     "West"),
    (12.95, 74.85, "Dakshina Kannada","Karnataka",     "West"),
    # ── KERALA ──────────────────────────────────────────────────────────────
    (12.80, 74.88, "Kasaragod",       "Kerala",        "West"),
    (12.60, 74.90, "Kasaragod",       "Kerala",        "West"),
    (12.40, 74.98, "Kannur",          "Kerala",        "West"),
    (12.20, 75.05, "Kannur",          "Kerala",        "West"),
    (12.00, 75.15, "Kannur",          "Kerala",        "West"),
    (11.80, 75.25, "Kozhikode",       "Kerala",        "West"),
    (11.60, 75.38, "Kozhikode",       "Kerala",        "West"),
    (11.40, 75.55, "Kozhikode",       "Kerala",        "West"),
    (11.20, 75.70, "Malappuram",      "Kerala",        "West"),
    (11.00, 75.82, "Malappuram",      "Kerala",        "West"),
    (10.80, 75.90, "Thrissur",        "Kerala",        "West"),
    (10.60, 76.00, "Thrissur",        "Kerala",        "West"),
    (10.40, 76.10, "Ernakulam",       "Kerala",        "West"),
    (10.20, 76.18, "Ernakulam",       "Kerala",        "West"),
    (10.00, 76.22, "Alappuzha",       "Kerala",        "West"),
    ( 9.80, 76.28, "Alappuzha",       "Kerala",        "West"),
    ( 9.60, 76.32, "Alappuzha",       "Kerala",        "West"),
    ( 9.40, 76.40, "Kollam",          "Kerala",        "West"),
    ( 9.20, 76.52, "Kollam",          "Kerala",        "West"),
    ( 9.00, 76.60, "Kollam",          "Kerala",        "West"),
    ( 8.80, 76.70, "Thiruvananthapuram","Kerala",      "West"),
    ( 8.60, 76.82, "Thiruvananthapuram","Kerala",      "West"),
    ( 8.40, 76.95, "Thiruvananthapuram","Kerala",      "West"),
    # ── SOUTH TIP ───────────────────────────────────────────────────────────
    ( 8.20, 77.20, "Kanyakumari",     "Tamil Nadu",    "South"),
    ( 8.08, 77.40, "Kanyakumari",     "Tamil Nadu",    "South"),
    ( 8.05, 77.55, "Kanyakumari",     "Tamil Nadu",    "South"),
    ( 8.10, 77.70, "Kanyakumari",     "Tamil Nadu",    "South"),
    ( 8.15, 77.85, "Kanyakumari",     "Tamil Nadu",    "South"),
    ( 8.20, 78.00, "Tirunelveli",     "Tamil Nadu",    "East"),
    # ── TAMIL NADU ──────────────────────────────────────────────────────────
    ( 8.30, 78.12, "Tirunelveli",     "Tamil Nadu",    "East"),
    ( 8.45, 78.25, "Thoothukudi",     "Tamil Nadu",    "East"),
    ( 8.60, 78.40, "Thoothukudi",     "Tamil Nadu",    "East"),
    ( 8.78, 78.55, "Ramanathapuram",  "Tamil Nadu",    "East"),
    ( 9.00, 79.00, "Ramanathapuram",  "Tamil Nadu",    "East"),
    ( 9.20, 79.20, "Ramanathapuram",  "Tamil Nadu",    "East"),
    ( 9.40, 79.40, "Pudukottai",      "Tamil Nadu",    "East"),
    ( 9.60, 79.52, "Pudukottai",      "Tamil Nadu",    "East"),
    ( 9.80, 79.60, "Thanjavur",       "Tamil Nadu",    "East"),
    (10.00, 79.72, "Thanjavur",       "Tamil Nadu",    "East"),
    (10.20, 79.82, "Nagapattinam",    "Tamil Nadu",    "East"),
    (10.40, 79.85, "Nagapattinam",    "Tamil Nadu",    "East"),
    (10.60, 79.88, "Nagapattinam",    "Tamil Nadu",    "East"),
    (10.80, 79.85, "Karaikal",        "Puducherry",    "East"),
    (11.00, 79.82, "Cuddalore",       "Tamil Nadu",    "East"),
    (11.20, 79.80, "Cuddalore",       "Tamil Nadu",    "East"),
    (11.40, 79.78, "Villupuram",      "Tamil Nadu",    "East"),
    (11.60, 79.75, "Villupuram",      "Tamil Nadu",    "East"),
    (11.80, 79.78, "Puducherry",      "Puducherry",    "East"),
    (11.95, 79.85, "Puducherry",      "Puducherry",    "East"),
    (12.10, 79.90, "Kancheepuram",    "Tamil Nadu",    "East"),
    (12.30, 80.10, "Kancheepuram",    "Tamil Nadu",    "East"),
    (12.50, 80.18, "Chengalpattu",    "Tamil Nadu",    "East"),
    (12.65, 80.22, "Chennai",         "Tamil Nadu",    "East"),
    (12.80, 80.25, "Chennai",         "Tamil Nadu",    "East"),
    (12.95, 80.25, "Chennai",         "Tamil Nadu",    "East"),
    (13.15, 80.25, "Thiruvallur",     "Tamil Nadu",    "East"),
    (13.35, 80.22, "Thiruvallur",     "Tamil Nadu",    "East"),
    # ── ANDHRA PRADESH ──────────────────────────────────────────────────────
    (13.55, 80.18, "Nellore",         "Andhra Pradesh","East"),
    (13.75, 80.12, "Nellore",         "Andhra Pradesh","East"),
    (13.95, 80.05, "Nellore",         "Andhra Pradesh","East"),
    (14.15, 80.00, "Nellore",         "Andhra Pradesh","East"),
    (14.35, 80.00, "Nellore",         "Andhra Pradesh","East"),
    (14.55, 80.05, "Nellore",         "Andhra Pradesh","East"),
    (14.75, 80.08, "Prakasam",        "Andhra Pradesh","East"),
    (15.00, 80.15, "Prakasam",        "Andhra Pradesh","East"),
    (15.25, 80.22, "Bapatla",         "Andhra Pradesh","East"),
    (15.50, 80.32, "Bapatla",         "Andhra Pradesh","East"),
    (15.75, 80.48, "Krishna",         "Andhra Pradesh","East"),
    (16.00, 80.80, "Krishna",         "Andhra Pradesh","East"),
    (16.15, 81.10, "Krishna",         "Andhra Pradesh","East"),
    (16.25, 81.38, "West Godavari",   "Andhra Pradesh","East"),
    (16.38, 81.60, "West Godavari",   "Andhra Pradesh","East"),
    (16.50, 81.78, "East Godavari",   "Andhra Pradesh","East"),
    (16.65, 82.00, "East Godavari",   "Andhra Pradesh","East"),
    (16.85, 82.18, "East Godavari",   "Andhra Pradesh","East"),
    (17.00, 82.35, "East Godavari",   "Andhra Pradesh","East"),
    (17.15, 82.50, "Kakinada",        "Andhra Pradesh","East"),
    (17.30, 82.68, "Kakinada",        "Andhra Pradesh","East"),
    (17.50, 82.85, "Vizianagaram",    "Andhra Pradesh","East"),
    (17.70, 83.00, "Visakhapatnam",   "Andhra Pradesh","East"),
    (17.88, 83.20, "Visakhapatnam",   "Andhra Pradesh","East"),
    (18.05, 83.40, "Visakhapatnam",   "Andhra Pradesh","East"),
    (18.20, 83.60, "Vizianagaram",    "Andhra Pradesh","East"),
    (18.38, 84.00, "Srikakulam",      "Andhra Pradesh","East"),
    (18.55, 84.22, "Srikakulam",      "Andhra Pradesh","East"),
    (18.75, 84.50, "Srikakulam",      "Andhra Pradesh","East"),
    (18.90, 84.72, "Srikakulam",      "Andhra Pradesh","East"),
    # ── ODISHA ──────────────────────────────────────────────────────────────
    (19.10, 84.95, "Ganjam",          "Odisha",        "East"),
    (19.28, 85.10, "Ganjam",          "Odisha",        "East"),
    (19.45, 85.22, "Ganjam",          "Odisha",        "East"),
    (19.60, 85.38, "Ganjam",          "Odisha",        "East"),
    (19.75, 85.50, "Ganjam",          "Odisha",        "East"),
    (19.90, 85.65, "Puri",            "Odisha",        "East"),
    (20.00, 85.80, "Puri",            "Odisha",        "East"),
    (20.10, 86.00, "Puri",            "Odisha",        "East"),
    (20.20, 86.20, "Puri",            "Odisha",        "East"),
    (20.30, 86.40, "Kendrapara",      "Odisha",        "East"),
    (20.42, 86.62, "Kendrapara",      "Odisha",        "East"),
    (20.55, 86.80, "Kendrapara",      "Odisha",        "East"),
    (20.65, 87.00, "Bhadrak",         "Odisha",        "East"),
    (20.75, 87.18, "Bhadrak",         "Odisha",        "East"),
    (20.88, 87.35, "Balasore",        "Odisha",        "East"),
    (21.00, 87.52, "Balasore",        "Odisha",        "East"),
    (21.12, 87.62, "Balasore",        "Odisha",        "East"),
    # ── WEST BENGAL ─────────────────────────────────────────────────────────
    (21.25, 87.72, "Purba Medinipur", "West Bengal",   "East"),
    (21.40, 87.82, "Purba Medinipur", "West Bengal",   "East"),
    (21.52, 87.95, "Purba Medinipur", "West Bengal",   "East"),
    (21.62, 88.10, "Purba Medinipur", "West Bengal",   "East"),
    (21.72, 88.25, "South 24 Parganas","West Bengal",  "East"),
    (21.82, 88.40, "South 24 Parganas","West Bengal",  "East"),
    (21.92, 88.50, "South 24 Parganas","West Bengal",  "East"),
    (22.02, 88.58, "South 24 Parganas","West Bengal",  "East"),
    (21.88, 88.72, "South 24 Parganas","West Bengal",  "East"),
    (21.72, 88.85, "South 24 Parganas","West Bengal",  "East"),
    (21.60, 88.98, "South 24 Parganas","West Bengal",  "East"),
    # ── ANDAMAN & NICOBAR ───────────────────────────────────────────────────
    (13.68, 93.00, "North Andaman",   "A&N Islands",   "East"),
    (13.45, 92.90, "North Andaman",   "A&N Islands",   "East"),
    (13.20, 93.08, "North Andaman",   "A&N Islands",   "East"),
    (12.90, 92.85, "Middle Andaman",  "A&N Islands",   "East"),
    (12.55, 92.75, "Middle Andaman",  "A&N Islands",   "East"),
    (12.10, 92.72, "Middle Andaman",  "A&N Islands",   "East"),
    (11.68, 92.68, "South Andaman",   "A&N Islands",   "East"),
    (11.50, 92.72, "South Andaman",   "A&N Islands",   "East"),
    (11.35, 92.78, "South Andaman",   "A&N Islands",   "East"),
    (11.65, 92.90, "South Andaman",   "A&N Islands",   "East"),
    (10.70, 92.55, "South Andaman",   "A&N Islands",   "East"),
    (10.20, 92.52, "Ritchies Arch",   "A&N Islands",   "East"),
    ( 9.18, 92.72, "Little Andaman",  "A&N Islands",   "East"),
    ( 8.10, 93.55, "Car Nicobar",     "A&N Islands",   "East"),
    ( 7.40, 93.85, "Central Nicobar", "A&N Islands",   "East"),
    ( 6.85, 93.95, "Central Nicobar", "A&N Islands",   "East"),
    ( 7.00, 94.20, "Great Nicobar",   "A&N Islands",   "East"),
    ( 6.75, 93.85, "Great Nicobar",   "A&N Islands",   "East"),
    # ── LAKSHADWEEP ─────────────────────────────────────────────────────────
    (10.57, 72.63, "Kavaratti",       "Lakshadweep",   "West"),
    (11.23, 72.78, "Chetlat",         "Lakshadweep",   "West"),
    (12.28, 72.60, "Amini",           "Lakshadweep",   "West"),
    (10.10, 73.65, "Kalpeni",         "Lakshadweep",   "West"),
    ( 9.68, 74.10, "Suheli",          "Lakshadweep",   "West"),
    ( 8.30, 73.05, "Minicoy",         "Lakshadweep",   "West"),
]


def interpolate_nodes(waypoints, spacing_km=8.0):
    rows = []
    for i in range(len(waypoints) - 1):
        lat1, lon1, district, state, side = waypoints[i]
        lat2, lon2, _, _, _               = waypoints[i + 1]
        dlat    = lat2 - lat1
        dlon    = lon2 - lon1
        mid_lat = (lat1 + lat2) / 2
        dist_km = np.sqrt(
            (dlat * 111.0) ** 2 +
            (dlon * 111.0 * np.cos(np.radians(mid_lat))) ** 2
        )
        n_steps = max(2, int(dist_km / spacing_km))
        for j in range(n_steps):
            t = j / n_steps
            rows.append({
                "lat":        round(lat1 + t * dlat, 5),
                "lon":        round(lon1 + t * dlon, 5),
                "district":   district,
                "state":      state,
                "coast_side": side,
            })
    last = waypoints[-1]
    rows.append({"lat": last[0], "lon": last[1], "district": last[2],
                 "state": last[3], "coast_side": last[4]})
    df = pd.DataFrame(rows).drop_duplicates(["lat", "lon"]).reset_index(drop=True)
    df["node_id"] = [f"NODE_{i+1:04d}" for i in range(len(df))]
    return df


def try_incois_wfs():
    url = (
        "https://www.incois.gov.in/geoserver/pfz/ows"
        "?service=WFS&version=1.0.0&request=GetFeature"
        "&typeName=pfz:nodes&outputFormat=application/json"
    )
    try:
        r = requests.get(url, timeout=8)
        if r.status_code == 200 and "features" in r.text:
            import json
            rows = []
            for feat in r.json().get("features", []):
                c = feat["geometry"]["coordinates"]
                p = feat.get("properties", {})
                rows.append({"node_id": p.get("node_id",""), "lat": round(c[1],5),
                              "lon": round(c[0],5), "district": p.get("district",""),
                              "state": p.get("state",""), "coast_side": p.get("coast_side","")})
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
        if len(existing) >= 1000:
            print(f"Nodes already seeded: {len(existing)} nodes at {out_path}")
            return
        print(f"Found only {len(existing)} nodes — regenerating with denser grid...")

    print("Seeding INCOIS coastal nodes...")

    df = try_incois_wfs()
    if df.empty:
        for spacing in [8.0, 6.5, 5.5, 4.5]:
            df = interpolate_nodes(COAST_SEGMENTS, spacing_km=spacing)
            print(f"  Spacing {spacing:.1f} km -> {len(df)} nodes")
            if len(df) >= 1100:
                break

    df.to_csv(out_path, index=False)
    print(f"\nSaved {len(df)} nodes -> {out_path}")
    print("\nNode distribution by state:")
    print(df["state"].value_counts().to_string())
    print("\nNote: For exact INCOIS coordinates contact:")
    print("  https://www.incois.gov.in/portal/contact.jsp")


if __name__ == "__main__":
    main()