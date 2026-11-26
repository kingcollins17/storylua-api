"""Worldbuilding feature routers."""

from fastapi import APIRouter

from app.features.worlds.routers.worlds import (
    location_router,
    lore_router,
    world_router,
)

router = APIRouter()
router.include_router(world_router)
router.include_router(location_router)
router.include_router(lore_router)

__all__ = ["router"]

