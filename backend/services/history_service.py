from typing import Any

from sqlalchemy.orm import Session

from backend.models.history import PredictionHistory
from backend.models.user import User


def save_prediction_if_authenticated(
    db: Session,
    user: User | None,
    feature_type: str,
    input_payload: dict[str, Any],
    result_payload: dict[str, Any],
    confidence: float | None = None,
    image_path: str | None = None,
) -> None:
    """Persist prediction history to the database when a user is signed in."""
    if user is None:
        return
    record = PredictionHistory(
        user_id=user.id,
        feature_type=feature_type,
        input_payload=input_payload,
        result_payload=result_payload,
        confidence=confidence,
        image_path=image_path,
    )
    db.add(record)
    db.commit()
