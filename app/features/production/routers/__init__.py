"""Production feature routers."""

from fastapi import APIRouter

from app.features.production.routers.production import (
    export_detail_router,
    exports_router,
    pages_router,
    panel_detail_router,
    scene_panels_router,
    storyboard_router,
)

router = APIRouter()
router.include_router(storyboard_router)
router.include_router(scene_panels_router)
router.include_router(panel_detail_router)
router.include_router(pages_router)
router.include_router(exports_router)
router.include_router(export_detail_router)

__all__ = ["router"]

