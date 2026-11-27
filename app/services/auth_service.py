"""Authentication and user account services."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.exceptions import ConflictError, ForbiddenError, UnauthorizedError
from app.models import User
from app.schemas import TokenResponse, UserLogin, UserRegister, UserResponse
from app.security import create_access_token, hash_password, verify_password


def _build_token_response(user: User) -> TokenResponse:
    """Create a TokenResponse payload for an authenticated user."""
    token, expires_in = create_access_token(user.id, user.is_admin)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=expires_in,
        user=UserResponse.model_validate(user),
    )


def register_user(db: Session, payload: UserRegister) -> TokenResponse:
    """Register a new customer account and issue an initial access token."""
    normalized_email = payload.email.strip().lower()
    existing = db.scalar(select(User).where(func.lower(User.email) == normalized_email))
    if existing is not None:
        raise ConflictError("An account with this email address already exists.")

    user = User(
        email=normalized_email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        is_active=True,
        is_admin=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _build_token_response(user)


def authenticate_user(db: Session, payload: UserLogin) -> TokenResponse:
    """Validate user credentials and issue a signed JWT access token."""
    normalized_email = payload.email.strip().lower()
    user = db.scalar(select(User).where(func.lower(User.email) == normalized_email))
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise UnauthorizedError("Invalid email or password.")
    if not user.is_active:
        raise ForbiddenError("This account has been deactivated.")
    return _build_token_response(user)
