"""Database model for users."""

from __future__ import annotations

from pydantic import EmailStr
from sqlmodel import Field

from app.core.models.base import BaseModel


class User(BaseModel, table=True):
    """Database table model for users."""

    __tablename__ = "users"

    email: EmailStr | None = Field(
        default=None,
        index=True,
        unique=True,
        nullable=True,
        max_length=255,
    )
    full_name: str | None = Field(default=None, max_length=255)
    hashed_password: str | None = Field(default=None, nullable=True)

