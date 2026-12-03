from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.core.limiter import limiter
from backend.core.security import get_current_user, get_optional_current_user
from backend.models.user import User
from backend.schemas.chat import ChatHistoryItem, ChatResponse
from backend.schemas.predictions import SupportedLanguage
from backend.services.chat_service import generate_chat_reply, get_chat_history
from backend.services.disease_service import validate_and_load_image

router = APIRouter(prefix="/chat", tags=["AI Chatbot"])


@router.post("", response_model=ChatResponse)
@limiter.limit("30/minute")
async def chat_endpoint(
    request: Request,
    message: str = Form(..., min_length=1, max_length=2000),
    language: SupportedLanguage | None = Form(default=None),
    session_id: str = Form(default="default", min_length=1, max_length=64),
    file: UploadFile | None = File(default=None),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
) -> ChatResponse:
    """Multilingual Gemini farming assistant supporting text and optional leaf/crop image."""
    resolved_lang = language or (current_user.preferred_language if current_user else "en")
    image_bytes: bytes | None = None
    image_mime: str | None = None

    if file is not None:
        image_bytes = await file.read()
        if not image_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Attached image is empty.",
            )
        validate_and_load_image(image_bytes, file.content_type)
        image_mime = file.content_type or "image/jpeg"

    return await generate_chat_reply(
        db=db,
        user=current_user,
        message=message.strip(),
        language=resolved_lang,
        session_id=session_id,
        image_bytes=image_bytes,
        image_mime=image_mime,
    )


@router.get("/history", response_model=list[ChatHistoryItem])
def chat_history_endpoint(
    session_id: str = Query(default="default", min_length=1, max_length=64),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ChatHistoryItem]:
    """Retrieve persisted chat turns for the authenticated user."""
    return get_chat_history(db, user_id=current_user.id, session_id=session_id, limit=limit)
