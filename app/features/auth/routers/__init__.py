"""Auth feature routers."""

from fastapi import APIRouter

from app.features.auth.routers.auth import router as auth_router

router = APIRouter()
router.include_router(auth_router)

__all__ = ["router"]

