"""Authentication endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import select

from app.core.deps import SessionDep
from app.core.models.user import User
from app.core.security import (
    create_access_token,
    create_guest_token,
    hash_password,
    verify_password,
)
from app.features.auth.schemas import GuestTokenResponse, RegisterRequest, TokenResponse
from app.features.users.schemas import UserPublic

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
async def register(
    payload: RegisterRequest,
    session: SessionDep,
) -> UserPublic:
    """Create a new user account."""
    result = await session.exec(select(User).where(User.email == payload.email))
    if result.first() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )

    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return UserPublic.model_validate(user)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login for access token",
)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    session: SessionDep,
) -> TokenResponse:
    """Authenticate with email (as username) and password to receive a JWT."""
    result = await session.exec(select(User).where(User.email == form_data.username))
    user = result.first()
    if user is None or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user account",
        )

    token = create_access_token(subject=str(user.id))
    return TokenResponse(access_token=token)


@router.post(
    "/guest",
    response_model=GuestTokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create an anonymous guest session token",
)
async def create_guest_session() -> GuestTokenResponse:
    """Issue a guest JWT so mobile clients can create projects before signing up."""
    guest_id, token = create_guest_token()
    return GuestTokenResponse(guest_id=guest_id, access_token=token)

