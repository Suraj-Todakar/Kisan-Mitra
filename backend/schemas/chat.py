from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    language: str
    source: str
    has_image: bool = False


class ChatHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: str
    role: str
    content: str
    language: str
    has_image: bool
    created_at: datetime
