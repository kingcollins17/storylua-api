"""Users feature routers."""

from fastapi import APIRouter

from app.features.users.routers.users import router as users_router

router = APIRouter()
router.include_router(users_router)

__all__ = ["router"]

