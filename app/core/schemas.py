"""Shared API response schemas."""

from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class BaseResponse(BaseModel, Generic[T]):
    """Standard API response envelope."""

    detail: str
    data: T


class PaginatedData(BaseModel, Generic[T]):
    """Generic paginated list payload."""

    items: list[T]
    page: int
    per_page: int
    total: int
    total_pages: int

