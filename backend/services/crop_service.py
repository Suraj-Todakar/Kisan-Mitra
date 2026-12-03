from functools import lru_cache

import joblib
import numpy as np
import pandas as pd

from backend.ml.common import ARTIFACTS_DIR
from backend.schemas.predictions import (
    CropCandidate,
    CropRecommendRequest,
    CropRecommendResponse,
)

CROP_SEASON_NOTES: dict[str, str] = {
    "rice": "Thrives in Kharif/monsoon with standing water or high rainfall.",
    "maize": "Suitable for Kharif and Rabi with well-drained loamy soil.",
    "chickpea": "Cool Rabi pulse crop; fixes atmospheric nitrogen.",
    "kidneybeans": "Best in cool-to-moderate temperatures with light irrigation.",
    "pigeonpeas": "Drought-tolerant Kharif pulse; ideal for intercropping.",
    "mothbeans": "Arid/semi-arid legume tolerant to heat and low rainfall.",
    "mungbean": "Short-duration Kharif/summer pulse improving soil fertility.",
    "blackgram": "Warm humid Kharif/Rabi pulse with moderate moisture.",
    "lentil": "Cool-season Rabi pulse requiring minimal irrigation.",
    "pomegranate": "Semi-arid fruit crop; avoid waterlogging.",
    "banana": "Year-round tropical crop needing high potassium and moisture.",
    "mango": "Warm subtropical orchard crop with dry flowering season.",
    "grapes": "Perennial vine thriving in warm dry weather with drip irrigation.",
    "watermelon": "Summer cucurbit suited to sandy-loam warm soils.",
    "muskmelon": "Warm dry summer crop with low humidity during ripening.",
    "apple": "Temperate hill orchard crop requiring winter chilling hours.",
    "orange": "Subtropical citrus preferring well-drained neutral soils.",
    "papaya": "Fast-growing tropical crop sensitive to frost and waterlogging.",
    "coconut": "Coastal humid perennial needing high rainfall and potassium.",
    "cotton": "Black cotton soil Kharif fiber crop with warm sunny boll opening.",
    "jute": "Warm humid alluvial-soil fiber crop with high monsoon rainfall.",
    "coffee": "Shade-grown hill plantation crop with well-distributed rain.",
}


@lru_cache(maxsize=1)
def _load_crop_bundle() -> dict:
    model_path = ARTIFACTS_DIR / "crop_model.joblib"
    if not model_path.exists():
        raise FileNotFoundError("Crop model artifact missing. Run train_crop.py first.")
    return joblib.load(model_path)


def recommend_crops(payload: CropRecommendRequest) -> CropRecommendResponse:
    """Return top-3 recommended crops with confidence scores."""
    bundle = _load_crop_bundle()
    model = bundle["model"]
    le = bundle["label_encoder"]
    cols = bundle["feature_columns"]

    features = pd.DataFrame(
        [[payload.N, payload.P, payload.K, payload.temperature, payload.humidity, payload.ph, payload.rainfall]],
        columns=cols,
    )
    probs = model.predict_proba(features)[0]
    top_indices = np.argsort(probs)[::-1][:3]

    top_crops = []
    for idx in top_indices:
        crop_name = str(le.inverse_transform([idx])[0])
        top_crops.append(
            CropCandidate(
                crop=crop_name,
                confidence=round(float(probs[idx]), 4),
                season_note=CROP_SEASON_NOTES.get(
                    crop_name.lower(),
                    "Ensure balanced NPK fertilization and local sowing window alignment.",
                ),
            )
        )

    return CropRecommendResponse(
        top_crops=top_crops,
        model_type=str(bundle.get("model_type", "random_forest")),
        input_summary=payload.model_dump(),
    )
