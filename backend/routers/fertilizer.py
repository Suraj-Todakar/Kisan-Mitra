from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.core.limiter import limiter
from backend.core.security import get_optional_current_user
from backend.models.user import User
from backend.schemas.predictions import FertilizerSuggestRequest, FertilizerSuggestResponse
from backend.services.fertilizer_service import suggest_fertilizer
from backend.services.history_service import save_prediction_if_authenticated

router = APIRouter(prefix="/fertilizer", tags=["Fertilizer Suggestion"])


@router.post("/suggest", response_model=FertilizerSuggestResponse)
@limiter.limit("30/minute")
def suggest_fertilizer_endpoint(
    request: Request,
    payload: FertilizerSuggestRequest,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
) -> FertilizerSuggestResponse:
    """Suggest optimal fertilizer, quantity, and application tips."""
    result = suggest_fertilizer(payload)
    save_prediction_if_authenticated(
        db=db,
        user=current_user,
        feature_type="fertilizer",
        input_payload=payload.model_dump(),
        result_payload=result.model_dump(),
        confidence=result.confidence,
    )
    return result
