import io
import json
from functools import lru_cache

import numpy as np
from fastapi import HTTPException, status
from PIL import Image, UnidentifiedImageError

from backend.ml.common import ARTIFACTS_DIR
from backend.ml.disease_kb import (
    format_class_display_name,
    get_disease_details,
    get_low_confidence_message,
)
from backend.ml.gradcam import compute_gradcam_overlay
from backend.schemas.predictions import (
    DiseaseDetails,
    DiseasePredictResponse,
    DiseasePredictionItem,
)

MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10 MB
CONFIDENCE_THRESHOLD = 0.70


@lru_cache(maxsize=1)
def _load_disease_assets() -> tuple[object, list[str]]:
    import tensorflow as tf

    keras_path = ARTIFACTS_DIR / "disease_model.keras"
    classes_path = ARTIFACTS_DIR / "disease_classes.json"
    if not keras_path.exists() or not classes_path.exists():
        raise FileNotFoundError(
            "Disease model artifacts missing. Run `python -m backend.ml.train_disease` first."
        )
    model = tf.keras.models.load_model(keras_path)
    classes = json.loads(classes_path.read_text(encoding="utf-8"))
    return model, classes


def validate_and_load_image(raw_bytes: bytes, content_type: str | None) -> Image.Image:
    """Validate uploaded bytes as a safe RGB leaf image."""
    if not raw_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(raw_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image exceeds the 10 MB upload limit.",
        )
    if content_type and not content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type '{content_type}'. Please upload a JPG, PNG, or WEBP image.",
        )
    try:
        img = Image.open(io.BytesIO(raw_bytes))
        img.verify()
        img = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or corrupted image file. Please upload a valid leaf photo.",
        ) from exc
    return img


def predict_plant_disease(
    raw_bytes: bytes,
    content_type: str | None,
    language: str = "en",
) -> DiseasePredictResponse:
    """Run plant leaf disease inference, Grad-CAM explanation, and multilingual treatment lookup."""
    img = validate_and_load_image(raw_bytes, content_type)
    model, classes = _load_disease_assets()

    resized = img.resize((224, 224))
    arr = np.asarray(resized, dtype=np.float32)
    batch = np.expand_dims(arr, axis=0)

    probs = model.predict(batch, verbose=0)[0]
    top_indices = np.argsort(probs)[::-1][:3]

    top_predictions = [
        DiseasePredictionItem(
            class_name=classes[int(idx)],
            display_name=format_class_display_name(classes[int(idx)]),
            confidence=round(float(probs[int(idx)]), 4),
        )
        for idx in top_indices
    ]

    best_idx = int(top_indices[0])
    best_conf = float(probs[best_idx])
    best_class = classes[best_idx]
    _, gradcam_overlay = compute_gradcam_overlay(model, resized, class_index=best_idx)

    if best_conf < CONFIDENCE_THRESHOLD:
        return DiseasePredictResponse(
            uncertain=True,
            confidence_threshold=CONFIDENCE_THRESHOLD,
            message=get_low_confidence_message(language),
            top_predictions=top_predictions,
            details=None,
            gradcam_overlay=gradcam_overlay,
            language=language,
        )

    details_dict = get_disease_details(best_class, language=language)
    return DiseasePredictResponse(
        uncertain=False,
        confidence_threshold=CONFIDENCE_THRESHOLD,
        message=f"Detected {details_dict['name']} ({best_conf * 100:.1f}% confidence).",
        top_predictions=top_predictions,
        details=DiseaseDetails(**details_dict),
        gradcam_overlay=gradcam_overlay,
        language=language,
    )
