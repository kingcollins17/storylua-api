"""Shared exception handling utilities for API endpoints."""

from typing import NoReturn

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError


def raise_http_exception(exc: Exception) -> NoReturn:
    """Re-raise HTTPException or convert an unexpected error into an HTTPException."""
    if isinstance(exc, HTTPException):
        raise exc
    if isinstance(exc, IntegrityError):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Database integrity error: {exc.orig or exc}",
        ) from exc
    if isinstance(exc, SQLAlchemyError):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {exc}",
        ) from exc
    if isinstance(exc, ValueError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc) or "Invalid request value",
        ) from exc
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=f"Internal server error: {exc}",
    ) from exc

