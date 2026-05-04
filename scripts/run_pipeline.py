"""
scripts/run_pipeline.py
Master orchestrator — runs all pipeline steps in order.

Usage:
    python scripts/run_pipeline.py                    # full pipeline, all species
    python scripts/run_pipeline.py --steps 1 2 3      # only fetch + satellite + features
    python scripts/run_pipeline.py --species indian_mackerel oil_sardine
    python scripts/run_pipeline.py --inference-only   # just run today's inference
"""
import argparse
import subprocess
import sys
from datetime import date
from pathlib import Path

BASE = Path(__file__).parent.parent


def run(cmd: list[str], desc: str):
    print(f"\n{'='*60}")
    print(f"STEP: {desc}")
    print(f"{'='*60}")
    result = subprocess.run(
        [sys.executable] + cmd,
        cwd=str(BASE),
    )
    if result.returncode != 0:
        print(f"\nERROR in step: {desc}")
        print("Fix the error above and re-run, or skip with --steps")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="PFZ Pipeline Orchestrator")
    parser.add_argument("--steps", nargs="+", type=int, default=[1, 2, 3, 4, 5],
                        help="Which steps to run (1=occurrences 2=satellite 3=features 4=train 5=inference)")
    parser.add_argument("--species", nargs="*", help="Specific species IDs")
    parser.add_argument("--date", default=str(date.today()))
    parser.add_argument("--inference-only", action="store_true")
    args = parser.parse_args()

    if args.inference_only:
        args.steps = [5]

    species_args = ["--species"] + args.species if args.species else []

    print(f"\nPFZ Pipeline  |  {args.date}  |  Steps: {args.steps}")
    print(f"Species: {'ALL' if not args.species else ', '.join(args.species)}\n")

    if 1 in args.steps:
        run(
            ["pipeline/01_fetch_occurrences.py"] + species_args,
            "1 — Fetch occurrences (OBIS + GBIF + iNaturalist)"
        )

    if 2 in args.steps:
        run(
            ["pipeline/02_fetch_satellite.py", "--source", "bio-oracle"],
            "2 — Fetch satellite data (Bio-Oracle)"
        )

    if 3 in args.steps:
        run(
            ["pipeline/03_build_feature_grid.py"],
            "3 — Build feature grids"
        )

    if 4 in args.steps:
        run(
            ["pipeline/04_train_models.py"] + species_args,
            "4 — Train XGBoost models"
        )

    if 5 in args.steps:
        run(
            ["pipeline/05_run_inference.py", "--date", args.date],
            f"5 — Run PFZ inference for {args.date}"
        )

    print(f"\n{'='*60}")
    print("Pipeline complete!")
    print(f"{'='*60}")
    print(f"\nNext:")
    print(f"  uvicorn api.main:app --reload --port 8000")
    print(f"  cd frontend && npm run dev")


if __name__ == "__main__":
    main()
