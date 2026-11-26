"""Narrative feature routers."""

from fastapi import APIRouter

from app.features.narrative.routers.narrative import (
    chapter_detail_router,
    chapters_router,
    outline_router,
    scene_detail_router,
    scenes_router,
)

router = APIRouter()
router.include_router(outline_router)
router.include_router(chapters_router)
router.include_router(chapter_detail_router)
router.include_router(scenes_router)
router.include_router(scene_detail_router)

__all__ = ["router"]

