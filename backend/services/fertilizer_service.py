from functools import lru_cache

import joblib
import numpy as np
import pandas as pd

from backend.ml.common import ARTIFACTS_DIR
from backend.schemas.predictions import (
    FertilizerSuggestRequest,
    FertilizerSuggestResponse,
)

FERTILIZER_GUIDANCE: dict[str, tuple[str, list[str]]] = {
    "Urea": (
        "90–110 kg/ha (split in 2–3 doses)",
        [
            "Apply 50% as basal dose and split the rest at active tillering/vegetative stage.",
            "Avoid broadcasting before heavy rain to prevent leaching loss.",
        ],
    ),
    "DAP": (
        "100–125 kg/ha (basal application)",
        [
            "Incorporate into soil near the root zone at sowing time.",
            "Supplies both Nitrogen (18%) and Phosphorus (46%) for early root growth.",
        ],
    ),
    "14-35-14": (
        "100–130 kg/ha at planting",
        [
            "Best when soil phosphorus is low relative to nitrogen and potassium.",
            "Follow up with light irrigation after incorporation.",
        ],
    ),
    "28-28": (
        "110–140 kg/ha",
        [
            "Balanced N-P starter fertilizer; supplement with MOP if soil K is low.",
            "Apply in moist soil to improve nutrient uptake.",
        ],
    ),
    "17-17-17": (
        "125–150 kg/ha",
        [
            "Balanced NPK complex for vegetative growth and flowering.",
            "Combine with 2–3 tonnes/ha farmyard manure for better soil structure.",
        ],
    ),
    "20-20": (
        "110–135 kg/ha",
        [
            "Suitable for moderate-fertility soils needing equal N and P support.",
            "Top-dress nitrogen separately if crop shows pale leaves later.",
        ],
    ),
    "10-26-26": (
        "100–125 kg/ha",
        [
            "Ideal basal fertilizer when both Phosphorus and Potassium are deficient.",
            "Improves root establishment, fruit/grain filling, and stress tolerance.",
        ],
    ),
}


@lru_cache(maxsize=1)
def _load_fertilizer_bundle() -> dict:
    model_path = ARTIFACTS_DIR / "fertilizer_model.joblib"
    if not model_path.exists():
        raise FileNotFoundError("Fertilizer model artifact missing. Run train_fertilizer.py first.")
    return joblib.load(model_path)


def suggest_fertilizer(payload: FertilizerSuggestRequest) -> FertilizerSuggestResponse:
    """Predict best fertilizer, dosage, and practical agronomic tips."""
    bundle = _load_fertilizer_bundle()
    pipeline = bundle["pipeline"]
    le = bundle["label_encoder"]

    row = pd.DataFrame(
        [
            {
                "Soil Type": payload.soil_type.strip(),
                "Crop Type": payload.crop.strip(),
                "Temparature": payload.temperature,
                "Humidity": payload.humidity,
                "Moisture": payload.moisture,
                "Nitrogen": payload.nitrogen,
                "Potassium": payload.potassium,
                "Phosphorous": payload.phosphorous,
            }
        ]
    )
    probs = pipeline.predict_proba(row)[0]
    top_indices = np.argsort(probs)[::-1][:3]

    best_name = str(le.inverse_transform([top_indices[0]])[0])
    best_conf = round(float(probs[top_indices[0]]), 4)
    dosage, tips = FERTILIZER_GUIDANCE.get(
        best_name,
        (
            "100–125 kg/ha (verify with local soil test)",
            ["Apply in split doses alongside organic compost and adequate moisture."],
        ),
    )

    alternatives = [
        {
            "fertilizer": str(le.inverse_transform([idx])[0]),
            "confidence": round(float(probs[idx]), 4),
        }
        for idx in top_indices[1:]
    ]

    return FertilizerSuggestResponse(
        recommended_fertilizer=best_name,
        confidence=best_conf,
        quantity_per_hectare=dosage,
        application_tips=tips,
        alternatives=alternatives,
    )
