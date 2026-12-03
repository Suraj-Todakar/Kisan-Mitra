"""Train and evaluate the Crop Recommendation model (RandomForest vs XGBoost).

Input features: N, P, K, temperature, humidity, ph, rainfall
Output: top 3 recommended crops with confidence scores.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBClassifier

from backend.ml.common import (
    ARTIFACTS_DIR,
    DATA_DIR,
    ensure_artifact_dirs,
    save_confusion_matrix_plot,
    save_metrics,
)

FEATURE_COLUMNS = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
TARGET_COLUMN = "label"

# Agronomic crop profiles used ONLY when --allow-synthetic is explicitly requested
SYNTHETIC_CROP_PROFILES: dict[str, tuple[tuple[float, float], ...]] = {
    "rice": ((80, 15), (47, 10), (40, 8), (24, 3), (82, 5), (6.4, 0.5), (235, 35)),
    "maize": ((78, 15), (48, 10), (20, 5), (23, 3), (65, 8), (6.2, 0.5), (85, 20)),
    "chickpea": ((40, 10), (68, 10), (80, 10), (19, 3), (17, 4), (7.3, 0.5), (80, 15)),
    "kidneybeans": ((21, 8), (68, 10), (20, 5), (20, 3), (22, 4), (5.7, 0.4), (106, 20)),
    "pigeonpeas": ((21, 8), (68, 10), (20, 5), (28, 4), (48, 8), (5.8, 0.5), (149, 25)),
    "mothbeans": ((21, 8), (48, 10), (20, 5), (28, 3), (53, 8), (6.8, 0.6), (51, 15)),
    "mungbean": ((21, 8), (47, 8), (20, 5), (28, 3), (85, 5), (6.7, 0.4), (48, 12)),
    "blackgram": ((40, 10), (67, 10), (19, 5), (30, 3), (65, 6), (7.1, 0.4), (68, 12)),
    "lentil": ((19, 7), (68, 10), (19, 5), (24, 3), (65, 6), (6.9, 0.4), (46, 12)),
    "pomegranate": ((19, 7), (19, 7), (40, 8), (22, 3), (90, 4), (6.4, 0.4), (108, 15)),
    "banana": ((100, 15), (82, 12), (50, 8), (27, 2), (80, 5), (6.0, 0.4), (105, 18)),
    "mango": ((20, 8), (27, 8), (30, 6), (31, 3), (50, 6), (5.8, 0.5), (95, 15)),
    "grapes": ((23, 8), (132, 12), (200, 15), (24, 4), (82, 5), (6.0, 0.4), (70, 12)),
    "watermelon": ((99, 15), (17, 6), (50, 8), (26, 2), (85, 4), (6.5, 0.4), (51, 10)),
    "muskmelon": ((100, 15), (18, 6), (50, 8), (29, 2), (92, 3), (6.4, 0.3), (25, 6)),
    "apple": ((21, 8), (134, 12), (200, 15), (23, 3), (92, 4), (5.9, 0.4), (112, 15)),
    "orange": ((20, 8), (17, 6), (10, 4), (23, 3), (92, 4), (7.0, 0.4), (110, 15)),
    "papaya": ((50, 12), (59, 10), (50, 8), (34, 3), (92, 4), (6.7, 0.4), (142, 25)),
    "coconut": ((22, 8), (17, 6), (31, 6), (27, 2), (95, 3), (6.0, 0.4), (175, 25)),
    "cotton": ((118, 15), (46, 10), (20, 5), (24, 3), (80, 5), (6.9, 0.4), (80, 15)),
    "jute": ((78, 14), (47, 10), (40, 8), (25, 2), (80, 5), (6.7, 0.4), (175, 25)),
    "coffee": ((101, 15), (29, 8), (30, 6), (25, 2), (59, 6), (6.8, 0.4), (158, 25)),
}


def find_crop_csv(data_dir: Path | None = None) -> Path | None:
    search_dir = data_dir or (DATA_DIR / "crop_recommendation")
    if not search_dir.exists():
        return None
    for candidate in search_dir.rglob("*.csv"):
        return candidate
    return None


def generate_synthetic_crop_df(samples_per_class: int = 100, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows: list[dict[str, Any]] = []
    for crop, stats in SYNTHETIC_CROP_PROFILES.items():
        cols = [np.clip(rng.normal(mean, std, samples_per_class), 0.1, None) for mean, std in stats]
        for i in range(samples_per_class):
            rows.append(
                {
                    "N": round(float(cols[0][i]), 2),
                    "P": round(float(cols[1][i]), 2),
                    "K": round(float(cols[2][i]), 2),
                    "temperature": round(float(cols[3][i]), 2),
                    "humidity": round(float(np.clip(cols[4][i], 10, 100)), 2),
                    "ph": round(float(np.clip(cols[5][i], 3.5, 9.5)), 2),
                    "rainfall": round(float(cols[6][i]), 2),
                    "label": crop,
                }
            )
    return pd.DataFrame(rows)


def train_crop_model(
    csv_path: Path | None = None,
    allow_synthetic: bool = False,
    seed: int = 42,
) -> dict[str, Any]:
    """Train RandomForest and XGBoost on crop recommendation data and save best model."""
    ensure_artifact_dirs()
    resolved_csv = csv_path or find_crop_csv()

    if resolved_csv and resolved_csv.exists():
        df = pd.read_csv(resolved_csv)
        dataset_source = f"kaggle:{resolved_csv.name}"
    elif allow_synthetic:
        df = generate_synthetic_crop_df(samples_per_class=100, seed=seed)
        dataset_source = "synthetic_smoke_test"
    else:
        raise FileNotFoundError(
            "Crop recommendation CSV not found under data/crop_recommendation/. "
            "Run `python scripts/download_datasets.py --crop` or pass --allow-synthetic."
        )

    df = df.dropna(subset=FEATURE_COLUMNS + [TARGET_COLUMN]).copy()
    X = df[FEATURE_COLUMNS].astype(float)
    le = LabelEncoder()
    y = le.fit_transform(df[TARGET_COLUMN].astype(str))

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=seed, stratify=y
    )

    candidates = {
        "random_forest": RandomForestClassifier(
            n_estimators=250, max_depth=18, random_state=seed, n_jobs=-1
        ),
        "xgboost": XGBClassifier(
            n_estimators=220,
            max_depth=6,
            learning_rate=0.08,
            subsample=0.9,
            colsample_bytree=0.9,
            eval_metric="mlogloss",
            random_state=seed,
            n_jobs=-1,
        ),
    }

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    results: dict[str, dict[str, Any]] = {}
    best_name = ""
    best_model = None
    best_acc = -1.0

    for name, model in candidates.items():
        cv_scores = cross_val_score(model, X_train, y_train, cv=cv, scoring="accuracy")
        model.fit(X_train, y_train)
        preds = model.predict(X_test)
        acc = float(accuracy_score(y_test, preds))
        macro_f1 = float(f1_score(y_test, preds, average="macro"))
        results[name] = {
            "cv_accuracy_mean": round(float(cv_scores.mean()), 4),
            "cv_accuracy_std": round(float(cv_scores.std()), 4),
            "test_accuracy": round(acc, 4),
            "test_macro_f1": round(macro_f1, 4),
        }
        if acc > best_acc:
            best_acc = acc
            best_name = name
            best_model = model

    best_preds = best_model.predict(X_test)
    class_names = list(le.classes_)
    cm = confusion_matrix(y_test, best_preds)
    plot_path = save_confusion_matrix_plot(
        cm,
        class_names,
        f"Crop Recommendation Confusion Matrix ({best_name})",
        "crop_confusion_matrix.png",
        figsize=(12, 10),
    )

    bundle = {
        "model": best_model,
        "label_encoder": le,
        "feature_columns": FEATURE_COLUMNS,
        "model_type": best_name,
    }
    model_path = ARTIFACTS_DIR / "crop_model.joblib"
    joblib.dump(bundle, model_path)

    metrics = {
        "model": "crop_recommendation",
        "dataset_source": dataset_source,
        "num_rows": int(len(df)),
        "num_classes": int(len(class_names)),
        "classes": class_names,
        "selected_model": best_name,
        "candidates": results,
        "classification_report": classification_report(
            y_test, best_preds, target_names=class_names, output_dict=True
        ),
        "artifact_path": str(model_path),
        "plot_path": str(plot_path),
    }
    save_metrics("crop", metrics)
    return metrics


def main() -> int:
    parser = argparse.ArgumentParser(description="Train Crop Recommendation model")
    parser.add_argument("--csv", type=Path, default=None, help="Path to Crop_recommendation.csv")
    parser.add_argument(
        "--allow-synthetic",
        action="store_true",
        help="Use agronomic synthetic data if Kaggle CSV is not present",
    )
    args = parser.parse_args()
    metrics = train_crop_model(csv_path=args.csv, allow_synthetic=args.allow_synthetic)
    print(
        f"[OK] Crop Recommendation ({metrics['dataset_source']}): "
        f"selected={metrics['selected_model']}, "
        f"test_acc={metrics['candidates'][metrics['selected_model']]['test_accuracy']:.4f}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
