from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from app.features.users.schemas import UserPublic


class TokenResponse(BaseModel):
    """JWT access token response."""

    access_token: str
    token_type: str = "bearer"


class GuestTokenResponse(TokenResponse):
    """JWT token response for an anonymous guest session."""

    guest_id: UUID


class RegisterRequest(BaseModel):
    """Payload for registering a new user account (all fields optional for guest-first signup)."""

    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=255)


class RegisterResponse(TokenResponse):
    """Registration response containing the created user and JWT access token."""

    user: UserPublic
