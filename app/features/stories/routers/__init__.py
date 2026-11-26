"""Stories feature routers."""

from fastapi import APIRouter

from app.features.stories.routers.stories import router as stories_router

router = APIRouter()
router.include_router(stories_router)

__all__ = ["router"]

