"""Train and evaluate the Crop Yield Prediction model (Gradient Boosting Regressor).

Input features: State, District, Crop, Season, Area
Output: predicted yield (tonnes/hectare) and total expected production, reporting R² and MAE.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder

from backend.ml.common import (
    ARTIFACTS_DIR,
    DATA_DIR,
    ensure_artifact_dirs,
    save_metrics,
    save_regression_plot,
)

CATEGORICAL_COLS = ["State", "District", "Crop", "Season"]
NUMERIC_COLS = ["Area"]
TARGET_COL = "Yield"


def find_yield_csv(data_dir: Path | None = None) -> Path | None:
    search_dir = data_dir or (DATA_DIR / "crop_yield")
    if not search_dir.exists():
        return None
    for candidate in search_dir.rglob("*.csv"):
        return candidate
    return None


def _prepare_yield_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns={c: c.strip() for c in df.columns}).copy()
    if "State_Name" in df.columns and "State" not in df.columns:
        df = df.rename(columns={"State_Name": "State"})
    if "District_Name" in df.columns and "District" not in df.columns:
        df = df.rename(columns={"District_Name": "District"})
    if "District" not in df.columns:
        df["District"] = "All Districts"
    if "Yield" not in df.columns and {"Production", "Area"}.issubset(df.columns):
        area = pd.to_numeric(df["Area"], errors="coerce").replace(0, np.nan)
        prod = pd.to_numeric(df["Production"], errors="coerce")
        df["Yield"] = prod / area

    for col in CATEGORICAL_COLS:
        df[col] = df[col].astype(str).str.strip()
    df["Area"] = pd.to_numeric(df["Area"], errors="coerce")
    df["Yield"] = pd.to_numeric(df["Yield"], errors="coerce")
    df = df.dropna(subset=CATEGORICAL_COLS + ["Area", "Yield"])
    df = df[(df["Area"] > 0) & (df["Yield"] > 0) & (df["Yield"] < 150)]
    return df


def generate_synthetic_yield_df(num_rows: int = 1200, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    state_districts = {
        "Karnataka": ["Mandya", "Mysuru", "Belagavi"],
        "Punjab": ["Ludhiana", "Amritsar", "Patiala"],
        "Maharashtra": ["Nashik", "Pune", "Nagpur"],
        "Uttar Pradesh": ["Meerut", "Lucknow", "Varanasi"],
        "Tamil Nadu": ["Thanjavur", "Coimbatore", "Madurai"],
        "Andhra Pradesh": ["Guntur", "Krishna", "West Godavari"],
    }
    crop_base_yield = {
        "Rice": 3.8,
        "Wheat": 3.4,
        "Maize": 3.1,
        "Sugarcane": 72.0,
        "Cotton(lint)": 1.8,
        "Soyabean": 1.6,
        "Potato": 21.5,
        "Groundnut": 2.0,
    }
    season_mult = {"Kharif": 1.0, "Rabi": 1.08, "Whole Year": 1.15, "Summer": 0.92}
    state_mult = {
        "Punjab": 1.22,
        "Karnataka": 1.04,
        "Tamil Nadu": 1.10,
        "Maharashtra": 0.96,
        "Uttar Pradesh": 1.02,
        "Andhra Pradesh": 1.08,
    }

    rows: list[dict[str, Any]] = []
    states = list(state_districts.keys())
    crops = list(crop_base_yield.keys())
    seasons = list(season_mult.keys())

    for _ in range(num_rows):
        state = str(rng.choice(states))
        district = str(rng.choice(state_districts[state]))
        crop = str(rng.choice(crops))
        season = "Whole Year" if crop == "Sugarcane" else str(rng.choice(seasons))
        area = round(float(rng.uniform(0.5, 45.0)), 2)
        base = crop_base_yield[crop] * season_mult[season] * state_mult[state]
        noise = float(rng.normal(1.0, 0.08))
        yld = max(0.2, round(base * noise, 3))
        rows.append(
            {
                "State": state,
                "District": district,
                "Crop": crop,
                "Season": season,
                "Area": area,
                "Yield": yld,
            }
        )
    return pd.DataFrame(rows)


def train_yield_model(
    csv_path: Path | None = None,
    allow_synthetic: bool = False,
    seed: int = 42,
) -> dict[str, Any]:
    ensure_artifact_dirs()
    resolved_csv = csv_path or find_yield_csv()

    if resolved_csv and resolved_csv.exists():
        raw_df = pd.read_csv(resolved_csv)
        df = _prepare_yield_dataframe(raw_df)
        dataset_source = f"kaggle:{resolved_csv.name}"
    elif allow_synthetic:
        df = generate_synthetic_yield_df(num_rows=1200, seed=seed)
        dataset_source = "synthetic_smoke_test"
    else:
        raise FileNotFoundError(
            "Crop yield CSV not found under data/crop_yield/. "
            "Run `python scripts/download_datasets.py --yield` or pass --allow-synthetic."
        )

    X = df[CATEGORICAL_COLS + NUMERIC_COLS]
    y = df[TARGET_COL].astype(float).values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=seed
    )

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "cat",
                OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1),
                CATEGORICAL_COLS,
            ),
            ("num", "passthrough", NUMERIC_COLS),
        ]
    )

    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            (
                "regressor",
                HistGradientBoostingRegressor(
                    max_iter=300,
                    learning_rate=0.06,
                    max_leaf_nodes=45,
                    random_state=seed,
                ),
            ),
        ]
    )

    pipeline.fit(X_train, y_train)
    preds = np.clip(pipeline.predict(X_test), 0.05, None)

    r2 = float(r2_score(y_test, preds))
    mae = float(mean_absolute_error(y_test, preds))
    rmse = float(np.sqrt(mean_squared_error(y_test, preds)))

    plot_path = save_regression_plot(
        y_test,
        preds,
        f"Crop Yield Prediction (R²={r2:.3f}, MAE={mae:.3f})",
        "yield_actual_vs_predicted.png",
    )

    bundle = {
        "pipeline": pipeline,
        "categorical_columns": CATEGORICAL_COLS,
        "numeric_columns": NUMERIC_COLS,
        "known_states": sorted(df["State"].unique().tolist()),
        "known_crops": sorted(df["Crop"].unique().tolist()),
        "known_seasons": sorted(df["Season"].unique().tolist()),
    }
    model_path = ARTIFACTS_DIR / "yield_model.joblib"
    joblib.dump(bundle, model_path)

    metrics = {
        "model": "crop_yield_prediction",
        "algorithm": "HistGradientBoostingRegressor",
        "dataset_source": dataset_source,
        "num_rows": int(len(df)),
        "r2": round(r2, 4),
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "artifact_path": str(model_path),
        "plot_path": str(plot_path),
    }
    save_metrics("yield", metrics)
    return metrics


def main() -> int:
    parser = argparse.ArgumentParser(description="Train Crop Yield Prediction model")
    parser.add_argument("--csv", type=Path, default=None, help="Path to crop_yield.csv")
    parser.add_argument(
        "--allow-synthetic",
        action="store_true",
        help="Use agronomic synthetic data if Kaggle CSV is not present",
    )
    args = parser.parse_args()
    metrics = train_yield_model(csv_path=args.csv, allow_synthetic=args.allow_synthetic)
    print(
        f"[OK] Crop Yield ({metrics['dataset_source']}): "
        f"R2={metrics['r2']:.4f}, MAE={metrics['mae']:.4f}, RMSE={metrics['rmse']:.4f}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
