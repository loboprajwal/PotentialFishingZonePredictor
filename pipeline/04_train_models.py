"""
pipeline/04_train_models.py
Trains one XGBoost classifier per species on the feature grid.
Label: presence (1 = occurrence record, 0 = background point)

Outputs to data/models/:
  {species_id}_model.pkl      — trained XGBoost model
  {species_id}_features.json  — feature list (for inference)
  {species_id}_metrics.json   — CV accuracy, AUC, F1

Usage:
    python pipeline/04_train_models.py
    python pipeline/04_train_models.py --species indian_mackerel
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd
import numpy as np
import joblib
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.metrics import roc_auc_score, f1_score
from sklearn.preprocessing import LabelEncoder
import xgboost as xgb

sys.path.insert(0, str(Path(__file__).parent.parent))
from config.settings import PROC_DIR, MODELS_DIR
from config.species_config import TARGET_SPECIES, SPECIES_BY_ID


# ─────────────────────────────────────────────────────────────────────────────
# Feature columns used for training
# ─────────────────────────────────────────────────────────────────────────────
FEATURE_COLS = [
    "lat_grid", "lon_grid",
    "thetao_mean", "so_mean", "chl_mean", "ph_mean", "phyc_mean",
    "sst_anomaly", "log_chl_mean", "productivity_idx",
    "monsoon_flag", "lat_zone", "dist_from_coast",
    "catch_tonnes",
]

# Subset that must be present (others are optional, filled with 0)
REQUIRED_COLS = ["lat_grid", "lon_grid"]


# ─────────────────────────────────────────────────────────────────────────────
# Train one species
# ─────────────────────────────────────────────────────────────────────────────
def train_species(sp: dict) -> dict:
    sp_id    = sp["id"]
    feat_csv = PROC_DIR / f"{sp_id}_features.csv"

    if not feat_csv.exists():
        print(f"  SKIP {sp_id}: feature CSV not found. Run 03_build_feature_grid.py first.")
        return {}

    print(f"\n{'='*55}")
    print(f"Training: {sp_id}  ({sp['common_name']})")
    print(f"{'='*55}")

    df = pd.read_csv(feat_csv)
    print(f"  Loaded {len(df):,} rows")

    # Determine available feature columns
    avail_feats = [c for c in FEATURE_COLS if c in df.columns]
    print(f"  Features ({len(avail_feats)}): {avail_feats}")

    # Fill missing optional features with 0
    for c in FEATURE_COLS:
        if c not in df.columns:
            df[c] = 0.0

    X = df[FEATURE_COLS].fillna(0).values
    y = df["presence"].values

    # Class imbalance: positives are rare; sample background intelligently
    pos_idx = np.where(y == 1)[0]
    neg_idx = np.where(y == 0)[0]

    if len(pos_idx) < 10:
        print(f"  WARNING: only {len(pos_idx)} presence records — model will be unreliable.")
        print(f"  Run 01_fetch_occurrences.py to get more data.")

    # Sample background at 5× positive count (capped at 50k)
    n_neg_sample = min(len(neg_idx), max(len(pos_idx) * 5, 1000), 50_000)
    rng = np.random.default_rng(42)
    neg_sample = rng.choice(neg_idx, size=n_neg_sample, replace=False)

    idx = np.concatenate([pos_idx, neg_sample])
    X_train = X[idx]
    y_train = y[idx]
    print(f"  Training set: {len(pos_idx)} presence + {n_neg_sample} background = {len(idx)} total")

    # XGBoost model
    scale_pos_weight = len(neg_sample) / max(len(pos_idx), 1)
    model = xgb.XGBClassifier(
        n_estimators=300,
        max_depth=5,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        scale_pos_weight=scale_pos_weight,
        eval_metric="logloss",
        random_state=42,
        n_jobs=-1,
        verbosity=0,
    )

    # Cross-validation
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_results = cross_validate(
        model, X_train, y_train, cv=cv,
        scoring=["roc_auc", "f1"],
        return_train_score=False,
        n_jobs=-1,
    )
    auc_mean = cv_results["test_roc_auc"].mean()
    f1_mean  = cv_results["test_f1"].mean()
    print(f"  CV AUC  : {auc_mean:.3f}  ± {cv_results['test_roc_auc'].std():.3f}")
    print(f"  CV F1   : {f1_mean:.3f}  ± {cv_results['test_f1'].std():.3f}")

    # Fit final model on all training data
    model.fit(X_train, y_train)

    # Save
    model_path = MODELS_DIR / f"{sp_id}_model.pkl"
    joblib.dump(model, model_path)
    print(f"  Saved model → {model_path.name}")

    feats_path = MODELS_DIR / f"{sp_id}_features.json"
    with open(feats_path, "w") as f:
        json.dump(FEATURE_COLS, f, indent=2)

    metrics = {
        "species_id":   sp_id,
        "common_name":  sp["common_name"],
        "n_presence":   int(len(pos_idx)),
        "n_background": int(n_neg_sample),
        "cv_auc_mean":  round(float(auc_mean), 4),
        "cv_f1_mean":   round(float(f1_mean),  4),
    }
    metrics_path = MODELS_DIR / f"{sp_id}_metrics.json"
    with open(metrics_path, "w") as f:
        json.dump(metrics, f, indent=2)

    # Feature importances
    importances = pd.Series(
        model.feature_importances_, index=FEATURE_COLS
    ).sort_values(ascending=False)
    print(f"  Top features:\n{importances.head(5).to_string()}")

    return metrics


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--species", nargs="*")
    args = parser.parse_args()

    if args.species:
        species_list = [SPECIES_BY_ID[s] for s in args.species if s in SPECIES_BY_ID]
    else:
        species_list = TARGET_SPECIES

    print(f"\nTraining {len(species_list)} models → {MODELS_DIR}/\n")

    all_metrics = []
    for sp in species_list:
        m = train_species(sp)
        if m:
            all_metrics.append(m)

    # Summary table
    if all_metrics:
        summary = pd.DataFrame(all_metrics)[
            ["species_id", "n_presence", "cv_auc_mean", "cv_f1_mean"]
        ]
        print("\n── Model Summary ──────────────────────────────────────")
        print(summary.to_string(index=False))

    print("\nDone.")


if __name__ == "__main__":
    main()
