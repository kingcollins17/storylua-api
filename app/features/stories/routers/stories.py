"""REST endpoints for Stories."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Query, status
from sqlmodel import select

from app.core.deps import ActorDep, SessionDep, get_owned_story
from app.core.models.base import utc_now
from app.core.models.enums import StoryStatus
from app.core.models.story import Story
from app.features.stories.schemas import StoryBrief, StoryCreate, StoryRead, StoryUpdate

router = APIRouter(prefix="/stories", tags=["stories"])


@router.post(
    "",
    response_model=StoryRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new story project",
)
async def create_story(
    payload: StoryCreate,
    actor: ActorDep,
    session: SessionDep,
) -> StoryRead:
    story = Story(
        owner_id=actor.owner_id,  # type: ignore[arg-type]
        title=payload.title,
        initial_idea=payload.initial_idea,
        creation_mode=payload.creation_mode,
    )
    session.add(story)
    await session.commit()
    await session.refresh(story)
    return StoryRead.model_validate(story)


@router.get(
    "",
    response_model=list[StoryBrief],
    summary="List current user's stories",
)
async def list_stories(
    actor: ActorDep,
    session: SessionDep,
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[StoryBrief]:
    stmt = (
        select(Story)
        .where(Story.owner_id == actor.owner_id, Story.deleted_at.is_(None))  # type: ignore[union-attr]
        .order_by(Story.updated_at.desc())  # type: ignore[union-attr]
        .offset(offset)
        .limit(limit)
    )
    result = await session.exec(stmt)
    return [StoryBrief.model_validate(s) for s in result.all()]


@router.get(
    "/{story_id}",
    response_model=StoryRead,
    summary="Get a story by ID",
)
async def get_story(
    story_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> StoryRead:
    story = await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    return StoryRead.model_validate(story)


@router.patch(
    "/{story_id}",
    response_model=StoryRead,
    summary="Update a story",
)
async def patch_story(
    story_id: UUID,
    payload: StoryUpdate,
    actor: ActorDep,
    session: SessionDep,
) -> StoryRead:
    story = await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    for key, value in payload.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(story, key, value)
    session.add(story)
    await session.commit()
    await session.refresh(story)
    return StoryRead.model_validate(story)


@router.delete(
    "/{story_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a story (soft-delete)",
)
async def remove_story(
    story_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> None:
    story = await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    story.deleted_at = utc_now()
    story.status = StoryStatus.ARCHIVED
    session.add(story)
    await session.commit()

