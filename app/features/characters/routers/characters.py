"""REST endpoints for Characters."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, status
from sqlmodel import select

from app.core.deps import (
    ActorDep,
    SessionDep,
    get_owned_character,
    get_owned_story,
)
from app.core.models.character import Character
from app.core.models.enums import CharacterStatus
from app.features.characters.schemas import (
    CharacterBrief,
    CharacterCreate,
    CharacterRead,
    CharacterUpdate,
)

story_characters_router = APIRouter(prefix="/stories/{story_id}/characters", tags=["characters"])


@story_characters_router.post(
    "",
    response_model=CharacterRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a character for a story",
)
async def api_create_character(
    story_id: UUID,
    payload: CharacterCreate,
    actor: ActorDep,
    session: SessionDep,
) -> CharacterRead:
    await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    char = Character(
        story_id=story_id,
        name=payload.name,
        role=payload.role,
        age=payload.age,
        short_description=payload.short_description,
        backstory=payload.backstory,
        personality=payload.personality or {},
        appearance=payload.appearance or {},
    )
    session.add(char)
    await session.commit()
    await session.refresh(char)
    return CharacterRead.model_validate(char)


@story_characters_router.get(
    "",
    response_model=list[CharacterBrief],
    summary="List characters for a story",
)
async def api_list_characters(
    story_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> list[CharacterBrief]:
    await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    result = await session.exec(
        select(Character)
        .where(Character.story_id == story_id)
        .order_by(Character.sort_order, Character.created_at)
    )
    return [CharacterBrief.model_validate(c) for c in result.all()]


character_detail_router = APIRouter(prefix="/characters/{character_id}", tags=["characters"])


@character_detail_router.get(
    "",
    response_model=CharacterRead,
    summary="Get a character by ID",
)
async def api_get_character(
    character_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> CharacterRead:
    char = await get_owned_character(session, character_id, actor.owner_id)  # type: ignore[arg-type]
    return CharacterRead.model_validate(char)


@character_detail_router.patch(
    "",
    response_model=CharacterRead,
    summary="Update a character",
)
async def api_update_character(
    character_id: UUID,
    payload: CharacterUpdate,
    actor: ActorDep,
    session: SessionDep,
) -> CharacterRead:
    char = await get_owned_character(session, character_id, actor.owner_id)  # type: ignore[arg-type]
    for key, value in payload.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(char, key, value)
    session.add(char)
    await session.commit()
    await session.refresh(char)
    return CharacterRead.model_validate(char)


@character_detail_router.post(
    "/approve",
    response_model=CharacterRead,
    summary="Approve a character design",
)
async def api_approve_character(
    character_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> CharacterRead:
    char = await get_owned_character(session, character_id, actor.owner_id)  # type: ignore[arg-type]
    char.status = CharacterStatus.APPROVED
    session.add(char)
    await session.commit()
    await session.refresh(char)
    return CharacterRead.model_validate(char)


@character_detail_router.delete(
    "",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a character",
)
async def api_delete_character(
    character_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> None:
    char = await get_owned_character(session, character_id, actor.owner_id)  # type: ignore[arg-type]
    await session.delete(char)
    await session.commit()

