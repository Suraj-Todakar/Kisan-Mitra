"""Train and evaluate the Fertilizer Suggestion model.

Input features: crop, soil_type, nitrogen, phosphorous, potassium, temperature, humidity, moisture
Output: recommended fertilizer + confidence + application guidance.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, OneHotEncoder, StandardScaler

from backend.ml.common import (
    ARTIFACTS_DIR,
    DATA_DIR,
    ensure_artifact_dirs,
    save_confusion_matrix_plot,
    save_metrics,
)

CATEGORICAL_COLS = ["Soil Type", "Crop Type"]
NUMERIC_COLS = ["Temparature", "Humidity", "Moisture", "Nitrogen", "Potassium", "Phosphorous"]
TARGET_COL = "Fertilizer Name"

SYNTHETIC_FERTILIZER_RULES: list[tuple[str, tuple[int, int, int], str, str]] = [
    ("Urea", (10, 45, 35), "Loamy", "Wheat"),
    ("DAP", (40, 12, 35), "Clayey", "Paddy"),
    ("14-35-14", (25, 18, 28), "Sandy", "Maize"),
    ("28-28", (22, 22, 30), "Red", "Cotton"),
    ("17-17-17", (28, 28, 28), "Black", "Sugarcane"),
    ("20-20", (30, 30, 15), "Loamy", "Millets"),
    ("10-26-26", (18, 12, 12), "Red", "Ground Nuts"),
]


def find_fertilizer_csv(data_dir: Path | None = None) -> Path | None:
    search_dir = data_dir or (DATA_DIR / "fertilizer")
    if not search_dir.exists():
        return None
    for candidate in search_dir.rglob("*.csv"):
        return candidate
    return None


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    rename_map = {}
    for col in df.columns:
        clean = col.strip()
        lower = clean.lower()
        if lower == "temperature":
            rename_map[col] = "Temparature"
        elif lower == "phosphorus":
            rename_map[col] = "Phosphorous"
        else:
            rename_map[col] = clean
    return df.rename(columns=rename_map)


def generate_synthetic_fertilizer_df(rows_per_class: int = 90, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    soils = ["Sandy", "Loamy", "Black", "Red", "Clayey"]
    crops = ["Maize", "Sugarcane", "Cotton", "Tobacco", "Paddy", "Barley", "Wheat", "Millets", "Oil seeds", "Pulses", "Ground Nuts"]
    rows: list[dict[str, Any]] = []
    for fert, (n_m, p_m, k_m), pref_soil, pref_crop in SYNTHETIC_FERTILIZER_RULES:
        for _ in range(rows_per_class):
            soil = pref_soil if rng.random() < 0.65 else str(rng.choice(soils))
            crop = pref_crop if rng.random() < 0.65 else str(rng.choice(crops))
            rows.append(
                {
                    "Temparature": round(float(rng.uniform(22, 38)), 1),
                    "Humidity": round(float(rng.uniform(45, 78)), 1),
                    "Moisture": round(float(rng.uniform(28, 65)), 1),
                    "Soil Type": soil,
                    "Crop Type": crop,
                    "Nitrogen": int(np.clip(rng.normal(n_m, 4.5), 0, 120)),
                    "Potassium": int(np.clip(rng.normal(k_m, 4.5), 0, 120)),
                    "Phosphorous": int(np.clip(rng.normal(p_m, 4.5), 0, 120)),
                    "Fertilizer Name": fert,
                }
            )
    return pd.DataFrame(rows)


def train_fertilizer_model(
    csv_path: Path | None = None,
    allow_synthetic: bool = False,
    seed: int = 42,
) -> dict[str, Any]:
    ensure_artifact_dirs()
    resolved_csv = csv_path or find_fertilizer_csv()

    if resolved_csv and resolved_csv.exists():
        df = _normalize_columns(pd.read_csv(resolved_csv))
        dataset_source = f"kaggle:{resolved_csv.name}"
    elif allow_synthetic:
        df = generate_synthetic_fertilizer_df(rows_per_class=90, seed=seed)
        dataset_source = "synthetic_smoke_test"
    else:
        raise FileNotFoundError(
            "Fertilizer CSV not found under data/fertilizer/. "
            "Run `python scripts/download_datasets.py --fertilizer` or pass --allow-synthetic."
        )

    required = CATEGORICAL_COLS + NUMERIC_COLS + [TARGET_COL]
    df = df.dropna(subset=required).copy()

    X = df[CATEGORICAL_COLS + NUMERIC_COLS]
    le = LabelEncoder()
    y = le.fit_transform(df[TARGET_COL].astype(str))

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=seed, stratify=y
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_COLS),
            ("num", StandardScaler(), NUMERIC_COLS),
        ]
    )

    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            (
                "classifier",
                RandomForestClassifier(
                    n_estimators=220, max_depth=16, random_state=seed, n_jobs=-1
                ),
            ),
        ]
    )

    pipeline.fit(X_train, y_train)
    preds = pipeline.predict(X_test)
    acc = float(accuracy_score(y_test, preds))
    macro_f1 = float(f1_score(y_test, preds, average="macro"))

    class_names = list(le.classes_)
    cm = confusion_matrix(y_test, preds)
    plot_path = save_confusion_matrix_plot(
        cm,
        class_names,
        "Fertilizer Suggestion Confusion Matrix",
        "fertilizer_confusion_matrix.png",
        figsize=(8, 6),
    )

    bundle = {
        "pipeline": pipeline,
        "label_encoder": le,
        "categorical_columns": CATEGORICAL_COLS,
        "numeric_columns": NUMERIC_COLS,
        "known_soils": sorted(df["Soil Type"].astype(str).unique().tolist()),
        "known_crops": sorted(df["Crop Type"].astype(str).unique().tolist()),
    }
    model_path = ARTIFACTS_DIR / "fertilizer_model.joblib"
    joblib.dump(bundle, model_path)

    metrics = {
        "model": "fertilizer_suggestion",
        "dataset_source": dataset_source,
        "num_rows": int(len(df)),
        "num_classes": int(len(class_names)),
        "classes": class_names,
        "test_accuracy": round(acc, 4),
        "test_macro_f1": round(macro_f1, 4),
        "classification_report": classification_report(
            y_test, preds, target_names=class_names, output_dict=True
        ),
        "artifact_path": str(model_path),
        "plot_path": str(plot_path),
    }
    save_metrics("fertilizer", metrics)
    return metrics


def main() -> int:
    parser = argparse.ArgumentParser(description="Train Fertilizer Suggestion model")
    parser.add_argument("--csv", type=Path, default=None, help="Path to Fertilizer Prediction.csv")
    parser.add_argument(
        "--allow-synthetic",
        action="store_true",
        help="Use agronomic synthetic data if Kaggle CSV is not present",
    )
    args = parser.parse_args()
    metrics = train_fertilizer_model(csv_path=args.csv, allow_synthetic=args.allow_synthetic)
    print(
        f"[OK] Fertilizer Suggestion ({metrics['dataset_source']}): "
        f"test_acc={metrics['test_accuracy']:.4f}, macro_f1={metrics['test_macro_f1']:.4f}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
