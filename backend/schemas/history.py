from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class PredictionHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    feature_type: str
    input_payload: dict[str, Any]
    result_payload: dict[str, Any]
    confidence: float | None = None
    image_path: str | None = None
    created_at: datetime
