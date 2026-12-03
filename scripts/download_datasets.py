"""Download KisanMitra datasets from Kaggle and GitHub.

Usage:
    python scripts/download_datasets.py --all
    python scripts/download_datasets.py --crop --fertilizer --yield
    python scripts/download_datasets.py --disease

Requires Kaggle API credentials via ~/.kaggle/kaggle.json or
KAGGLE_USERNAME + KAGGLE_KEY environment variables.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"

KAGGLE_DATASETS = {
    "crop": {
        "slug": "atharvaingle/crop-recommendation-dataset",
        "dest": DATA_DIR / "crop_recommendation",
        "description": "Crop Recommendation Dataset (N, P, K, temp, humidity, pH, rainfall)",
    },
    "fertilizer": {
        "slug": "gdabhishek/fertilizer-prediction",
        "dest": DATA_DIR / "fertilizer",
        "description": "Fertilizer Prediction Dataset (Temp, Humidity, Moisture, Soil, Crop, NPK)",
    },
    "yield": {
        "slug": "akshatgupta7/crop-yield-in-indian-states-dataset",
        "dest": DATA_DIR / "crop_yield",
        "description": "Crop Yield in Indian States Dataset (State, Crop, Season, Area, Production, Yield)",
    },
    "plantvillage": {
        "slug": "abdallahalidev/plantvillage-dataset",
        "dest": DATA_DIR / "plantvillage",
        "description": "PlantVillage 38-class leaf disease dataset",
    },
    "plantdoc": {
        "slug": "nirmalsankalana/plantdoc-dataset",
        "dest": DATA_DIR / "plantdoc",
        "description": "PlantDoc field-style plant disease dataset",
    },
}


def has_kaggle_credentials() -> bool:
    kaggle_json = Path.home() / ".kaggle" / "kaggle.json"
    if kaggle_json.exists():
        return True
    return bool(os.getenv("KAGGLE_USERNAME") and os.getenv("KAGGLE_KEY"))


def download_kaggle_dataset(slug: str, dest: Path, description: str) -> bool:
    dest.mkdir(parents=True, exist_ok=True)
    print(f"\n==> Downloading {description}\n    Source: {slug}\n    Target: {dest}")
    cmd = [
        sys.executable,
        "-m",
        "kaggle.cli",
        "datasets",
        "download",
        "-d",
        slug,
        "-p",
        str(dest),
        "--unzip",
    ]
    result = subprocess.run(cmd, check=False)
    if result.returncode != 0:
        print(f"[WARN] Failed to download {slug} (exit code {result.returncode}).")
        return False
    print(f"[OK] Downloaded to {dest}")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Download datasets for KisanMitra ML models")
    parser.add_argument("--all", action="store_true", help="Download all 4 datasets + PlantDoc")
    parser.add_argument("--crop", action="store_true", help="Download crop recommendation dataset")
    parser.add_argument("--fertilizer", action="store_true", help="Download fertilizer dataset")
    parser.add_argument("--yield", dest="crop_yield", action="store_true", help="Download crop yield dataset")
    parser.add_argument("--disease", action="store_true", help="Download PlantVillage + PlantDoc")
    args = parser.parse_args()

    selected: list[str] = []
    if args.all or not (args.crop or args.fertilizer or args.crop_yield or args.disease):
        selected = ["crop", "fertilizer", "yield", "plantvillage", "plantdoc"]
    else:
        if args.crop:
            selected.append("crop")
        if args.fertilizer:
            selected.append("fertilizer")
        if args.crop_yield:
            selected.append("yield")
        if args.disease:
            selected.extend(["plantvillage", "plantdoc"])

    if not has_kaggle_credentials():
        print(
            "Kaggle credentials not found.\n"
            "Please place kaggle.json at ~/.kaggle/kaggle.json (or set KAGGLE_USERNAME and KAGGLE_KEY),\n"
            "then re-run: python scripts/download_datasets.py --all\n"
        )
        return 1

    success = True
    for key in selected:
        cfg = KAGGLE_DATASETS[key]
        ok = download_kaggle_dataset(cfg["slug"], cfg["dest"], cfg["description"])
        success = success and ok

    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
