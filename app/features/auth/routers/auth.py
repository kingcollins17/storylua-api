"""Authentication endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Body, Depends, Form, HTTPException, status
from sqlmodel import select

from app.core.deps import SessionDep
from app.core.exceptions import raise_http_exception
from app.core.models.user import User
from app.core.schemas import BaseResponse
from app.core.security import (
    create_access_token,
    create_guest_token,
    hash_password,
    verify_password,
)
from app.features.auth.schemas import (
    GuestTokenResponse,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
)
from app.features.users.schemas import UserPublic

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginForm:
    """OAuth2-compatible form supporting email + password or user_id-only login."""

    def __init__(
        self,
        username: Annotated[str, Form()],
        password: Annotated[str, Form()] = "",
        grant_type: Annotated[str | None, Form()] = None,
        scope: Annotated[str, Form()] = "",
        client_id: Annotated[str | None, Form()] = None,
        client_secret: Annotated[str | None, Form()] = None,
    ) -> None:
        self.username = username
        self.password = password
        self.grant_type = grant_type
        self.scopes = scope.split()
        self.client_id = client_id
        self.client_secret = client_secret


@router.post(
    "/register",
    response_model=BaseResponse[RegisterResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
async def register(
    session: SessionDep,
    payload: Annotated[RegisterRequest, Body()] = RegisterRequest(),
) -> BaseResponse[RegisterResponse]:
    """Create a new user account (with or without email/password) and return a JWT."""
    try:
        if payload.email is not None:
            result = await session.exec(select(User).where(User.email == payload.email))
            if result.first() is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Email is already registered",
                )

        user = User(
            email=payload.email,
            hashed_password=hash_password(payload.password) if payload.password else None,
            full_name=payload.full_name,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        token = create_access_token(subject=str(user.id))
        return BaseResponse(
            detail="User registered successfully",
            data=RegisterResponse(
                access_token=token,
                user=UserPublic.model_validate(user),
            ),
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login for access token",
)
async def login(
    form_data: Annotated[LoginForm, Depends()],
    session: SessionDep,
) -> TokenResponse:
    """Authenticate with email + password or just user ID (as username) to receive a JWT."""
    try:
        credentials_error = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

        user: User | None = None
        try:
            user_id = UUID(form_data.username)
        except ValueError:
            user_id = None

        if user_id is not None:
            user = await session.get(User, user_id)
            if user is None:
                raise credentials_error
            if form_data.password and (
                user.hashed_password is None
                or not verify_password(form_data.password, user.hashed_password)
            ):
                raise credentials_error
        else:
            result = await session.exec(select(User).where(User.email == form_data.username))
            user = result.first()
            if (
                user is None
                or not form_data.password
                or user.hashed_password is None
                or not verify_password(form_data.password, user.hashed_password)
            ):
                raise credentials_error

        token = create_access_token(subject=str(user.id))
        return TokenResponse(access_token=token)
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)


@router.post(
    "/guest",
    response_model=BaseResponse[GuestTokenResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create an anonymous guest session token",
)
async def create_guest_session() -> BaseResponse[GuestTokenResponse]:
    """Issue a guest JWT so mobile clients can create projects before signing up."""
    try:
        guest_id, token = create_guest_token()
        return BaseResponse(
            detail="Guest session created",
            data=GuestTokenResponse(guest_id=guest_id, access_token=token),
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)
