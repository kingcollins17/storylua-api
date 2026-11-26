"""Health feature routers."""

from fastapi import APIRouter

from app.features.health.routers.health import router as health_router

router = APIRouter()
router.include_router(health_router)

__all__ = ["router"]

