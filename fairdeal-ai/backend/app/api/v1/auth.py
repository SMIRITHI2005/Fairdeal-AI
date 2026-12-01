"""Authentication endpoints for local dealership manager login."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import create_access_token, get_current_manager, verify_password
from app.models.audit import ManagerUser
from app.schemas import LoginRequest, TokenResponse, UserInfo

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Authenticate a manager against bcrypt password hashes and issue a signed JWT."""
    user = db.scalar(
        select(ManagerUser).where(ManagerUser.username == payload.username.strip())
    )
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token, exp = create_access_token(
        subject=user.username, role=user.role, full_name=user.full_name
    )
    return TokenResponse(
        access_token=token,
        expires_at=exp,
        username=user.username,
        full_name=user.full_name,
        role=user.role,
    )


@router.get("/me", response_model=UserInfo)
def read_current_user(current_user: ManagerUser = Depends(get_current_manager)) -> UserInfo:
    """Return authenticated manager profile."""
    return UserInfo(
        username=current_user.username,
        full_name=current_user.full_name,
        role=current_user.role,
    )
