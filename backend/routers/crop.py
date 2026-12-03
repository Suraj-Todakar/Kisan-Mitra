from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.core.limiter import limiter
from backend.core.security import get_optional_current_user
from backend.models.user import User
from backend.schemas.predictions import CropRecommendRequest, CropRecommendResponse
from backend.services.crop_service import recommend_crops
from backend.services.history_service import save_prediction_if_authenticated

router = APIRouter(prefix="/crop", tags=["Crop Recommendation"])


@router.post("/recommend", response_model=CropRecommendResponse)
@limiter.limit("30/minute")
def recommend_crop_endpoint(
    request: Request,
    payload: CropRecommendRequest,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
) -> CropRecommendResponse:
    """Recommend top 3 crops given soil NPK, pH, and climate measurements."""
    result = recommend_crops(payload)
    save_prediction_if_authenticated(
        db=db,
        user=current_user,
        feature_type="crop",
        input_payload=payload.model_dump(),
        result_payload=result.model_dump(),
        confidence=result.top_crops[0].confidence if result.top_crops else None,
    )
    return result
