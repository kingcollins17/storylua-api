"""Shared ownership verification helpers used across multiple feature routers."""

from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, status
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.models.character import Character
from app.core.models.narrative import Chapter, Scene
from app.core.models.production import ComicPage, ComicPanel
from app.core.models.story import Story
from app.core.models.world import World, WorldLocation, WorldLore


async def get_owned_story(
    session: AsyncSession,
    story_id: UUID,
    owner_id: UUID,
) -> Story:
    """Return a non-deleted story owned by *owner_id*, or raise 404."""
    story = await session.get(Story, story_id)
    if story is None or story.deleted_at is not None or story.owner_id != owner_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Story not found",
        )
    return story


async def get_owned_character(
    session: AsyncSession,
    character_id: UUID,
    owner_id: UUID,
) -> Character:
    """Return a character whose parent story is owned by *owner_id*, or raise 404."""
    char = await session.get(Character, character_id)
    if char is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")
    await get_owned_story(session, char.story_id, owner_id)
    return char


async def get_owned_chapter(
    session: AsyncSession,
    chapter_id: UUID,
    owner_id: UUID,
) -> Chapter:
    """Return a chapter whose parent story is owned by *owner_id*, or raise 404."""
    chapter = await session.get(Chapter, chapter_id)
    if chapter is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chapter not found")
    await get_owned_story(session, chapter.story_id, owner_id)
    return chapter


async def get_owned_scene(
    session: AsyncSession,
    scene_id: UUID,
    owner_id: UUID,
) -> Scene:
    """Return a scene whose parent story is owned by *owner_id*, or raise 404."""
    scene = await session.get(Scene, scene_id)
    if scene is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scene not found")
    await get_owned_chapter(session, scene.chapter_id, owner_id)
    return scene


async def get_owned_panel(
    session: AsyncSession,
    panel_id: UUID,
    owner_id: UUID,
) -> ComicPanel:
    """Return a comic panel whose parent story is owned by *owner_id*, or raise 404."""
    panel = await session.get(ComicPanel, panel_id)
    if panel is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Panel not found")
    page = await session.get(ComicPage, panel.page_id)
    if page is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Panel not found")
    await get_owned_scene(session, page.scene_id, owner_id)
    return panel


async def get_owned_location(
    session: AsyncSession,
    location_id: UUID,
    owner_id: UUID,
) -> WorldLocation:
    """Return a world location whose parent story is owned by *owner_id*, or raise 404."""
    loc = await session.get(WorldLocation, location_id)
    if loc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Location not found")
    world = await session.get(World, loc.world_id)
    if world is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Location not found")
    await get_owned_story(session, world.story_id, owner_id)
    return loc


async def get_owned_lore(
    session: AsyncSession,
    lore_id: UUID,
    owner_id: UUID,
) -> WorldLore:
    """Return a world lore entry whose parent story is owned by *owner_id*, or raise 404."""
    lore = await session.get(WorldLore, lore_id)
    if lore is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lore not found")
    world = await session.get(World, lore.world_id)
    if world is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lore not found")
    await get_owned_story(session, world.story_id, owner_id)
    return lore

