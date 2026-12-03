import json
from functools import lru_cache
from typing import Any

import joblib
import pandas as pd

from backend.ml.common import ARTIFACTS_DIR
from backend.schemas.predictions import YieldPredictRequest, YieldPredictResponse


@lru_cache(maxsize=1)
def _load_yield_bundle() -> dict:
    model_path = ARTIFACTS_DIR / "yield_model.joblib"
    if not model_path.exists():
        raise FileNotFoundError("Yield model artifact missing. Run train_yield.py first.")
    return joblib.load(model_path)


@lru_cache(maxsize=1)
def _load_yield_metrics() -> dict[str, Any]:
    metrics_path = ARTIFACTS_DIR / "yield_metrics.json"
    if not metrics_path.exists():
        return {}
    data = json.loads(metrics_path.read_text(encoding="utf-8"))
    return {
        "r2": data.get("r2"),
        "mae": data.get("mae"),
        "rmse": data.get("rmse"),
        "algorithm": data.get("algorithm"),
        "dataset_source": data.get("dataset_source"),
    }


def predict_yield(payload: YieldPredictRequest) -> YieldPredictResponse:
    """Predict crop yield per hectare and total expected production."""
    bundle = _load_yield_bundle()
    pipeline = bundle["pipeline"]

    row = pd.DataFrame(
        [
            {
                "State": payload.state.strip(),
                "District": payload.district.strip(),
                "Crop": payload.crop.strip(),
                "Season": payload.season.strip(),
                "Area": float(payload.area),
            }
        ]
    )
    pred_per_ha = max(0.05, float(pipeline.predict(row)[0]))
    total_prod = pred_per_ha * float(payload.area)

    return YieldPredictResponse(
        predicted_yield_per_hectare=round(pred_per_ha, 3),
        total_expected_production=round(total_prod, 2),
        unit="tonnes",
        model_metrics=_load_yield_metrics(),
    )
