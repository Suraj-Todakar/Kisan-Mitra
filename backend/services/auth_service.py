from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.core.security import create_access_token, hash_password, verify_password
from backend.models.history import PredictionHistory
from backend.models.user import User
from backend.schemas.auth import TokenResponse, UserOut, UserRegister, UserUpdate


def register_user(db: Session, payload: UserRegister) -> TokenResponse:
    """Register a new farmer account and return a JWT token."""
    normalized_email = payload.email.lower().strip()
    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        full_name=payload.full_name.strip(),
        email=normalized_email,
        phone=payload.phone.strip() if payload.phone else None,
        preferred_language=payload.preferred_language,
        state=payload.state.strip() if payload.state else None,
        district=payload.district.strip() if payload.district else None,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=user.id)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


def authenticate_user(db: Session, email: str, password: str) -> TokenResponse:
    """Authenticate an existing user by email and password."""
    normalized_email = email.lower().strip()
    user = db.query(User).filter(User.email == normalized_email).first()
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )

    token = create_access_token(subject=user.id)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


def update_user_profile(db: Session, user: User, payload: UserUpdate) -> User:
    """Update editable fields on the authenticated user's profile."""
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(user, field, value)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def list_user_history(
    db: Session,
    user_id: int,
    feature_type: str | None = None,
    limit: int = 50,
) -> list[PredictionHistory]:
    """Fetch recent prediction history entries for a user."""
    query = db.query(PredictionHistory).filter(PredictionHistory.user_id == user_id)
    if feature_type:
        query = query.filter(PredictionHistory.feature_type == feature_type)
    return (
        query.order_by(PredictionHistory.created_at.desc(), PredictionHistory.id.desc())
        .limit(limit)
        .all()
    )
