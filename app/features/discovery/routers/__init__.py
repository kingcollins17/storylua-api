"""Discovery feature routers."""

from fastapi import APIRouter

from app.features.discovery.routers.discovery import router as discovery_router

router = APIRouter()
router.include_router(discovery_router)

__all__ = ["router"]

