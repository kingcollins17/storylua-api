"""REST endpoints for Worldbuilding."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, status
from sqlmodel import select

from app.core.deps import (
    ActorDep,
    SessionDep,
    get_owned_location,
    get_owned_lore,
    get_owned_story,
)
from app.core.models.world import World, WorldLocation, WorldLore
from app.features.worlds.schemas import (
    LocationCreate,
    LocationRead,
    LocationUpdate,
    LoreCreate,
    LoreRead,
    LoreUpdate,
    WorldRead,
    WorldUpdate,
)

world_router = APIRouter(prefix="/stories/{story_id}/world", tags=["worldbuilding"])


@world_router.get("", response_model=WorldRead, summary="Get or create the world for a story")
async def api_get_world(
    story_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> WorldRead:
    await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    result = await session.exec(select(World).where(World.story_id == story_id))
    world = result.first()
    if world is None:
        world = World(story_id=story_id)
        session.add(world)
        await session.commit()
        await session.refresh(world)
    return WorldRead.model_validate(world)


@world_router.patch("", response_model=WorldRead, summary="Update the world")
async def api_update_world(
    story_id: UUID,
    payload: WorldUpdate,
    actor: ActorDep,
    session: SessionDep,
) -> WorldRead:
    await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    result = await session.exec(select(World).where(World.story_id == story_id))
    world = result.first()
    if world is None:
        world = World(story_id=story_id)
        session.add(world)
        await session.commit()
        await session.refresh(world)

    for key, value in payload.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(world, key, value)
    session.add(world)
    await session.commit()
    await session.refresh(world)
    return WorldRead.model_validate(world)


@world_router.post(
    "/locations",
    response_model=LocationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a location to the world",
)
async def api_create_location(
    story_id: UUID,
    payload: LocationCreate,
    actor: ActorDep,
    session: SessionDep,
) -> LocationRead:
    await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    result = await session.exec(select(World).where(World.story_id == story_id))
    world = result.first()
    if world is None:
        world = World(story_id=story_id)
        session.add(world)
        await session.commit()
        await session.refresh(world)

    loc = WorldLocation(
        world_id=world.id,
        name=payload.name,
        description=payload.description,
        location_type=payload.location_type,
        visual_description=payload.visual_description or {},
        continuity_notes=payload.continuity_notes,
    )
    session.add(loc)
    await session.commit()
    await session.refresh(loc)
    return LocationRead.model_validate(loc)


@world_router.get(
    "/locations",
    response_model=list[LocationRead],
    summary="List world locations",
)
async def api_list_locations(
    story_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> list[LocationRead]:
    await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    result = await session.exec(select(World).where(World.story_id == story_id))
    world = result.first()
    if world is None:
        return []
    locs_result = await session.exec(
        select(WorldLocation)
        .where(WorldLocation.world_id == world.id)
        .order_by(WorldLocation.created_at)
    )
    return [LocationRead.model_validate(l) for l in locs_result.all()]


location_router = APIRouter(prefix="/locations/{location_id}", tags=["worldbuilding"])


@location_router.patch("", response_model=LocationRead, summary="Update a location")
async def api_update_location(
    location_id: UUID,
    payload: LocationUpdate,
    actor: ActorDep,
    session: SessionDep,
) -> LocationRead:
    loc = await get_owned_location(session, location_id, actor.owner_id)  # type: ignore[arg-type]
    for key, value in payload.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(loc, key, value)
    session.add(loc)
    await session.commit()
    await session.refresh(loc)
    return LocationRead.model_validate(loc)


@location_router.delete("", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a location")
async def api_delete_location(
    location_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> None:
    loc = await get_owned_location(session, location_id, actor.owner_id)  # type: ignore[arg-type]
    await session.delete(loc)
    await session.commit()


@world_router.post(
    "/lore",
    response_model=LoreRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a lore entry",
)
async def api_create_lore(
    story_id: UUID,
    payload: LoreCreate,
    actor: ActorDep,
    session: SessionDep,
) -> LoreRead:
    await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    result = await session.exec(select(World).where(World.story_id == story_id))
    world = result.first()
    if world is None:
        world = World(story_id=story_id)
        session.add(world)
        await session.commit()
        await session.refresh(world)

    lore = WorldLore(
        world_id=world.id,
        category=payload.category,
        title=payload.title,
        content=payload.content,
    )
    session.add(lore)
    await session.commit()
    await session.refresh(lore)
    return LoreRead.model_validate(lore)


@world_router.get(
    "/lore",
    response_model=list[LoreRead],
    summary="List lore entries",
)
async def api_list_lore(
    story_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> list[LoreRead]:
    await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    result = await session.exec(select(World).where(World.story_id == story_id))
    world = result.first()
    if world is None:
        return []
    lore_result = await session.exec(
        select(WorldLore)
        .where(WorldLore.world_id == world.id)
        .order_by(WorldLore.created_at)
    )
    return [LoreRead.model_validate(e) for e in lore_result.all()]


lore_router = APIRouter(prefix="/world-lore/{lore_id}", tags=["worldbuilding"])


@lore_router.patch("", response_model=LoreRead, summary="Update a lore entry")
async def api_update_lore(
    lore_id: UUID,
    payload: LoreUpdate,
    actor: ActorDep,
    session: SessionDep,
) -> LoreRead:
    lore = await get_owned_lore(session, lore_id, actor.owner_id)  # type: ignore[arg-type]
    for key, value in payload.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(lore, key, value)
    session.add(lore)
    await session.commit()
    await session.refresh(lore)
    return LoreRead.model_validate(lore)

