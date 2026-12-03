from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.core.limiter import limiter
from backend.core.security import get_optional_current_user
from backend.models.user import User
from backend.schemas.predictions import DiseasePredictResponse, SupportedLanguage
from backend.services.disease_service import predict_plant_disease
from backend.services.history_service import save_prediction_if_authenticated

router = APIRouter(prefix="/disease", tags=["Plant Disease Detection"])


@router.post("/predict", response_model=DiseasePredictResponse)
@limiter.limit("20/minute")
async def predict_disease_endpoint(
    request: Request,
    file: UploadFile = File(...),
    language: SupportedLanguage | None = Form(default=None),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
) -> DiseasePredictResponse:
    """Detect plant leaf disease with Grad-CAM heatmap and localized treatment guidance."""
    resolved_lang = language or (current_user.preferred_language if current_user else "en")
    raw_bytes = await file.read()
    result = predict_plant_disease(
        raw_bytes=raw_bytes,
        content_type=file.content_type,
        language=resolved_lang,
    )

    top_conf = result.top_predictions[0].confidence if result.top_predictions else None
    stored_payload = result.model_dump(exclude={"gradcam_overlay"})
    save_prediction_if_authenticated(
        db=db,
        user=current_user,
        feature_type="disease",
        input_payload={"filename": file.filename or "leaf.jpg", "language": resolved_lang},
        result_payload=stored_payload,
        confidence=top_conf,
    )
    return result
