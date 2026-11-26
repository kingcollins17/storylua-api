"""Health check endpoint."""

from fastapi import APIRouter, HTTPException

from app.core.config import get_settings
from app.core.exceptions import raise_http_exception
from app.core.schemas import BaseResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=BaseResponse[dict[str, str]], summary="Health check")
async def health_check() -> BaseResponse[dict[str, str]]:
    """Return service health status."""
    try:
        settings = get_settings()
        return BaseResponse(
            detail="Service is healthy",
            data={
                "status": "ok",
                "service": settings.app_name,
                "environment": settings.app_env,
            },
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)
