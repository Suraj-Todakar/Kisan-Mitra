from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.core.limiter import limiter
from backend.core.security import get_optional_current_user
from backend.models.user import User
from backend.schemas.predictions import YieldPredictRequest, YieldPredictResponse
from backend.services.history_service import save_prediction_if_authenticated
from backend.services.yield_service import predict_yield

router = APIRouter(prefix="/yield", tags=["Crop Yield Prediction"])


@router.post("/predict", response_model=YieldPredictResponse)
@limiter.limit("30/minute")
def predict_yield_endpoint(
    request: Request,
    payload: YieldPredictRequest,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
) -> YieldPredictResponse:
    """Predict crop yield per hectare and total expected production."""
    result = predict_yield(payload)
    save_prediction_if_authenticated(
        db=db,
        user=current_user,
        feature_type="yield",
        input_payload=payload.model_dump(),
        result_payload=result.model_dump(),
        confidence=result.model_metrics.get("r2"),
    )
    return result
