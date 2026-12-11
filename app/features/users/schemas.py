"""Pydantic schemas for user data interchange."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class UserBase(BaseModel):
    """Shared user attributes."""

    email: EmailStr | None = Field(default=None, max_length=255)
    full_name: str | None = Field(default=None, max_length=255)


class UserCreate(BaseModel):
    """Payload for creating a user."""

    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=255)


class UserUpdate(BaseModel):
    """Payload for updating a user's profile and recovery credentials."""

    email: EmailStr | None = Field(default=None, max_length=255)
    full_name: str | None = Field(default=None, max_length=255)
    password: str | None = Field(default=None, min_length=8, max_length=128)


class UserPublic(UserBase):
    """Public user representation returned by API endpoints."""

    id: UUID
    created_at: datetime
    credit_balance: int = 0

    model_config = {"from_attributes": True}


class CreditBalanceRead(BaseModel):
    """Current credit balance for the authenticated user."""

    credit_balance: int

