from fastapi import APIRouter, Depends, Query, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.core.limiter import limiter
from backend.core.security import get_current_user
from backend.models.user import User
from backend.schemas.auth import TokenResponse, UserLogin, UserOut, UserRegister, UserUpdate
from backend.schemas.history import PredictionHistoryOut
from backend.services.auth_service import (
    authenticate_user,
    list_user_history,
    register_user,
    update_user_profile,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("20/minute")
def register(
    request: Request,
    payload: UserRegister,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Register a new farmer account and return an access token."""
    return register_user(db, payload)


@router.post("/login", response_model=TokenResponse)
@limiter.limit("30/minute")
def login(
    request: Request,
    payload: UserLogin,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate with email and password to receive a JWT access token."""
    return authenticate_user(db, payload.email, payload.password)


@router.post("/token", response_model=TokenResponse, include_in_schema=False)
@limiter.limit("30/minute")
def login_oauth2_form(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> TokenResponse:
    """OAuth2-compatible token endpoint for OpenAPI/Swagger authorization."""
    return authenticate_user(db, form_data.username, form_data.password)


@router.get("/me", response_model=UserOut)
def read_me(current_user: User = Depends(get_current_user)) -> User:
    """Get the currently authenticated user's profile."""
    return current_user


@router.patch("/me", response_model=UserOut)
def update_me(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    """Update the authenticated user's profile (language, location, contact)."""
    return update_user_profile(db, current_user, payload)


@router.get("/history", response_model=list[PredictionHistoryOut])
def read_history(
    feature_type: str | None = Query(default=None, pattern="^(crop|fertilizer|yield|disease)$"),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PredictionHistoryOut]:
    """List saved prediction history for the authenticated user."""
    return list_user_history(db, current_user.id, feature_type=feature_type, limit=limit)
