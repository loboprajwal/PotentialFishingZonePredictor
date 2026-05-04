"""
config/species_config.py
15 target species for the PFZ model — drawn from ecofish_golden.db
priority_tier='high' + commercial importance.

Each entry drives:
  - OBIS/GBIF occurrence fetch  (scientific_name, aphia_id)
  - Model weight in ensemble    (importance_weight)
  - Frontend display            (common_name, color)
"""

TARGET_SPECIES = [
    {
        "id":               "indian_mackerel",
        "scientific_name":  "Rastrelliger kanagurta",
        "common_name":      "Indian mackerel",
        "aphia_id":         None,          # filled by pipeline/01 via WoRMS
        "importance_weight": 1.0,          # normalised from CMFRI catch 2024
        "sst_range":        (24, 32),      # °C tolerance band for PFZ filter
        "depth_max":        100,           # metres
        "color":            "#1D9E75",
    },
    {
        "id":               "oil_sardine",
        "scientific_name":  "Sardinella longiceps",
        "common_name":      "Oil sardine",
        "aphia_id":         None,
        "importance_weight": 0.92,
        "sst_range":        (22, 30),
        "depth_max":        80,
        "color":            "#378ADD",
    },
    {
        "id":               "ribbon_fish",
        "scientific_name":  "Trichiurus lepturus",
        "common_name":      "Ribbon fish",
        "aphia_id":         None,
        "importance_weight": 0.87,
        "sst_range":        (22, 32),
        "depth_max":        200,
        "color":            "#D85A30",
    },
    {
        "id":               "penaeid_shrimp",
        "scientific_name":  "Penaeus monodon",
        "common_name":      "Penaeid shrimp",
        "aphia_id":         None,
        "importance_weight": 1.0,
        "sst_range":        (25, 34),
        "depth_max":        60,
        "color":            "#BA7517",
    },
    {
        "id":               "lesser_sardine",
        "scientific_name":  "Sardinella fimbriata",
        "common_name":      "Lesser sardine",
        "aphia_id":         None,
        "importance_weight": 0.57,
        "sst_range":        (23, 31),
        "depth_max":        80,
        "color":            "#7F77DD",
    },
    {
        "id":               "threadfin_bream",
        "scientific_name":  "Nemipterus japonicus",
        "common_name":      "Threadfin bream",
        "aphia_id":         None,
        "importance_weight": 0.46,
        "sst_range":        (22, 30),
        "depth_max":        100,
        "color":            "#D4537E",
    },
    {
        "id":               "scad",
        "scientific_name":  "Decapterus russelli",
        "common_name":      "Indian scad",
        "aphia_id":         None,
        "importance_weight": 0.39,
        "sst_range":        (23, 31),
        "depth_max":        150,
        "color":            "#639922",
    },
    {
        "id":               "seer_fish",
        "scientific_name":  "Scomberomorus commerson",
        "common_name":      "Seer fish",
        "aphia_id":         None,
        "importance_weight": 0.34,
        "sst_range":        (24, 32),
        "depth_max":        200,
        "color":            "#E24B4A",
    },
    {
        "id":               "anchovy",
        "scientific_name":  "Stolephorus indicus",
        "common_name":      "Indian anchovy",
        "aphia_id":         None,
        "importance_weight": 0.17,
        "sst_range":        (24, 33),
        "depth_max":        50,
        "color":            "#1D9E75",
    },
    {
        "id":               "squid",
        "scientific_name":  "Loligo duvaucelii",
        "common_name":      "Squid",
        "aphia_id":         None,
        "importance_weight": 0.34,
        "sst_range":        (22, 30),
        "depth_max":        300,
        "color":            "#534AB7",
    },
    {
        "id":               "croaker",
        "scientific_name":  "Johnius carutta",
        "common_name":      "Croaker",
        "aphia_id":         None,
        "importance_weight": 0.21,
        "sst_range":        (24, 32),
        "depth_max":        80,
        "color":            "#854F0B",
    },
    {
        "id":               "tuna_skipjack",
        "scientific_name":  "Katsuwonus pelamis",
        "common_name":      "Skipjack tuna",
        "aphia_id":         None,
        "importance_weight": 0.15,
        "sst_range":        (18, 30),
        "depth_max":        260,
        "color":            "#185FA5",
    },
    {
        "id":               "yellowfin_tuna",
        "scientific_name":  "Thunnus albacares",
        "common_name":      "Yellowfin tuna",
        "aphia_id":         None,
        "importance_weight": 0.14,
        "sst_range":        (18, 31),
        "depth_max":        300,
        "color":            "#993C1D",
    },
    {
        "id":               "silver_pomfret",
        "scientific_name":  "Pampus argenteus",
        "common_name":      "Silver pomfret",
        "aphia_id":         None,
        "importance_weight": 0.18,
        "sst_range":        (22, 30),
        "depth_max":        100,
        "color":            "#0F6E56",
    },
    {
        "id":               "bombay_duck",
        "scientific_name":  "Harpadon nehereus",
        "common_name":      "Bombay duck",
        "aphia_id":         None,
        "importance_weight": 0.17,
        "sst_range":        (24, 31),
        "depth_max":        80,
        "color":            "#72243E",
    },
]

# Quick lookup helpers
SPECIES_BY_ID  = {s["id"]:              s for s in TARGET_SPECIES}
SPECIES_BY_SCI = {s["scientific_name"]: s for s in TARGET_SPECIES}
