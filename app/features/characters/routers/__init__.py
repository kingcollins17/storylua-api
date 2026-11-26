"""Characters feature routers."""

from fastapi import APIRouter

from app.features.characters.routers.characters import (
    character_detail_router,
    story_characters_router,
)

router = APIRouter()
router.include_router(story_characters_router)
router.include_router(character_detail_router)

__all__ = ["router"]

