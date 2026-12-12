"""REST endpoints for Stories and the unified AI story chat."""

from __future__ import annotations

import math
from uuid import UUID

from fastapi import APIRouter, Body, HTTPException, Query, status
from sqlalchemy import func
from sqlmodel import select

from app.core.deps import (
    ActorDep,
    ImageGenDep,
    LLMDep,
    SessionDep,
    StorageDep,
    get_owned_character,
    get_owned_scene,
    get_owned_story,
)
from app.core.exceptions import raise_http_exception
from app.core.models.asset import AIJob
from app.core.models.base import utc_now
from app.core.models.enums import StoryStatus
from app.core.models.narrative import Chapter
from app.core.models.production import ComicPage
from app.core.models.story import Story
from app.core.schemas import BaseResponse, PaginatedData
from app.features.stories.agent import run_story_ai_chat
from app.features.stories.schemas import (
    AIJobRead,
    CharacterReferenceGenerateRequest,
    CharacterReferenceRead,
    ComicPageFull,
    ComicPageRenderRequest,
    ConversationMessageRead,
    StoryBrief,
    StoryChatRequest,
    StoryChatResponse,
    StoryCreate,
    StoryFull,
    StoryUpdate,
)
from app.features.stories.service import (
    delete_character_cascade,
    delete_scene_cascade,
    generate_and_link_character_reference,
    generate_and_link_comic_page_image,
    load_story_full,
    load_story_messages,
)

router = APIRouter(prefix="/stories", tags=["stories"])


@router.post(
    "",
    response_model=BaseResponse[StoryFull],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new story project",
)
async def create_story(
    payload: StoryCreate,
    actor: ActorDep,
    session: SessionDep,
) -> BaseResponse[StoryFull]:
    try:
        story = Story(
            owner_id=actor.owner_id,  # type: ignore[arg-type]
            title=payload.title,
            initial_idea=payload.initial_idea,
            creation_mode=payload.creation_mode,
        )
        session.add(story)
        await session.commit()
        await session.refresh(story)
        return BaseResponse(
            detail="Story created",
            data=await load_story_full(session, story),
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)


@router.get(
    "",
    response_model=BaseResponse[PaginatedData[StoryBrief]],
    summary="List current user's stories",
)
async def list_stories(
    actor: ActorDep,
    session: SessionDep,
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
) -> BaseResponse[PaginatedData[StoryBrief]]:
    try:
        base_filter = (
            Story.owner_id == actor.owner_id,
            Story.deleted_at.is_(None),  # type: ignore[union-attr]
        )
        count_res = await session.exec(
            select(func.count()).select_from(Story).where(*base_filter)
        )
        total = int(count_res.one())
        total_pages = math.ceil(total / per_page) if total else 0
        offset = (page - 1) * per_page

        stmt = (
            select(Story)
            .where(*base_filter)
            .order_by(Story.updated_at.desc())  # type: ignore[union-attr]
            .offset(offset)
            .limit(per_page)
        )
        result = await session.exec(stmt)
        items = [StoryBrief.model_validate(s) for s in result.all()]
        return BaseResponse(
            detail="Stories retrieved",
            data=PaginatedData(
                items=items,
                page=page,
                per_page=per_page,
                total=total,
                total_pages=total_pages,
            ),
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)


@router.get(
    "/{story_id}",
    response_model=BaseResponse[StoryFull],
    summary="Get a story by ID including all its parts",
)
async def get_story(
    story_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> BaseResponse[StoryFull]:
    try:
        story = await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
        return BaseResponse(
            detail="Story retrieved",
            data=await load_story_full(session, story),
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)


@router.patch(
    "/{story_id}",
    response_model=BaseResponse[StoryFull],
    summary="Update a story",
)
async def patch_story(
    story_id: UUID,
    payload: StoryUpdate,
    actor: ActorDep,
    session: SessionDep,
) -> BaseResponse[StoryFull]:
    try:
        story = await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
        for key, value in payload.model_dump(exclude_unset=True).items():
            if value is not None:
                setattr(story, key, value)
        session.add(story)
        await session.commit()
        await session.refresh(story)
        return BaseResponse(
            detail="Story updated",
            data=await load_story_full(session, story),
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)


@router.delete(
    "/{story_id}",
    response_model=BaseResponse[None],
    summary="Delete a story (soft-delete)",
)
async def remove_story(
    story_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> BaseResponse[None]:
    try:
        story = await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
        story.deleted_at = utc_now()
        story.status = StoryStatus.ARCHIVED
        session.add(story)
        await session.commit()
        return BaseResponse(detail="Story deleted", data=None)
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)


@router.post(
    "/{story_id}/chat",
    response_model=BaseResponse[StoryChatResponse],
    summary="Message the AI story assistant (guided or advanced mode)",
)
async def chat_with_story_ai(
    story_id: UUID,
    payload: StoryChatRequest,
    actor: ActorDep,
    session: SessionDep,
    llm_service: LLMDep,
) -> BaseResponse[StoryChatResponse]:
    """Send a message to the AI, which updates story parts in the DB via tool calls and returns the updated StoryFull."""
    try:
        story = await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
        result = await run_story_ai_chat(
            session=session,
            llm_service=llm_service,
            story=story,
            user_message=payload.message,
            mode=payload.mode,
        )
        return BaseResponse(
            detail="AI response generated",
            data=result,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)


@router.get(
    "/{story_id}/messages",
    response_model=BaseResponse[PaginatedData[ConversationMessageRead]],
    summary="Get paginated conversation history for a story",
)
async def list_story_messages(
    story_id: UUID,
    actor: ActorDep,
    session: SessionDep,
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
) -> BaseResponse[PaginatedData[ConversationMessageRead]]:
    """Return paginated conversation messages for the given story."""
    try:
        await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
        data = await load_story_messages(session, story_id, page=page, per_page=per_page)
        return BaseResponse(
            detail="Conversation history retrieved",
            data=data,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)


@router.post(
    "/{story_id}/characters/{character_id}/reference",
    response_model=BaseResponse[CharacterReferenceRead],
    status_code=status.HTTP_201_CREATED,
    summary="Generate and link a character reference image",
)
async def generate_character_reference_endpoint(
    story_id: UUID,
    character_id: UUID,
    actor: ActorDep,
    session: SessionDep,
    image_gen: ImageGenDep,
    storage: StorageDep,
    payload: CharacterReferenceGenerateRequest = Body(
        default_factory=CharacterReferenceGenerateRequest
    ),
) -> BaseResponse[CharacterReferenceRead]:
    """Generate a character reference image, upload to R2, and link it to the character."""
    try:
        story = await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
        char = await get_owned_character(session, character_id, actor.owner_id)  # type: ignore[arg-type]
        if char.story_id != story.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Character not found in this story",
            )
        ref = await generate_and_link_character_reference(
            session,
            image_gen,
            storage,
            story,
            char,
            prompt_override=payload.prompt_override,
            view_type=payload.view_type,
            steps=payload.steps,
            is_canonical=payload.is_canonical,
        )
        return BaseResponse(
            detail="Character reference generated",
            data=ref,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)


@router.post(
    "/{story_id}/scenes/{scene_id}/page/render",
    response_model=BaseResponse[ComicPageFull],
    status_code=status.HTTP_201_CREATED,
    summary="Render and link the single image for a scene's comic page",
)
async def render_comic_page_endpoint(
    story_id: UUID,
    scene_id: UUID,
    actor: ActorDep,
    session: SessionDep,
    image_gen: ImageGenDep,
    storage: StorageDep,
    payload: ComicPageRenderRequest = Body(default_factory=ComicPageRenderRequest),
) -> BaseResponse[ComicPageFull]:
    """Generate a single comic page image from the page and all its panels, upload to R2, and link it 1-to-1."""
    try:
        story = await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
        scene = await get_owned_scene(session, scene_id, actor.owner_id)  # type: ignore[arg-type]
        chapter = await session.get(Chapter, scene.chapter_id)
        if chapter is None or chapter.story_id != story.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Scene not found in this story",
            )

        page_res = await session.exec(select(ComicPage).where(ComicPage.scene_id == scene.id))
        page = page_res.first()
        if page is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No comic page found for this scene. Add panels first.",
            )

        rendered = await generate_and_link_comic_page_image(
            session,
            image_gen,
            storage,
            story,
            page,
            prompt_override=payload.prompt_override,
            steps=payload.steps,
        )
        return BaseResponse(
            detail="Comic page rendered",
            data=rendered,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)


@router.get(
    "/{story_id}/jobs/{job_id}",
    response_model=BaseResponse[AIJobRead],
    summary="Get status and output of a background AI job",
)
async def get_story_ai_job(
    story_id: UUID,
    job_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> BaseResponse[AIJobRead]:
    """Return the current status, output payload, or error of an AIJob belonging to the story."""
    try:
        story = await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
        job = await session.get(AIJob, job_id)
        if job is None or job.story_id != story.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="AI job not found",
            )
        return BaseResponse(
            detail="AI job retrieved",
            data=AIJobRead.model_validate(job),
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)


@router.delete(
    "/{story_id}/scenes/{scene_id}",
    response_model=BaseResponse[None],
    summary="Delete a scene and all its comic page, panels, storyboards, and assets",
)
async def delete_scene_endpoint(
    story_id: UUID,
    scene_id: UUID,
    actor: ActorDep,
    session: SessionDep,
    storage: StorageDep,
) -> BaseResponse[None]:
    """Delete a scene and cascade-delete its comic page, panels, dialogue, storyboards, and assets."""
    try:
        story = await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
        scene = await get_owned_scene(session, scene_id, actor.owner_id)  # type: ignore[arg-type]
        chapter = await session.get(Chapter, scene.chapter_id)
        if chapter is None or chapter.story_id != story.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Scene not found in this story",
            )
        await delete_scene_cascade(session, storage, scene)
        return BaseResponse(detail="Scene deleted", data=None)
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)


@router.delete(
    "/{story_id}/characters/{character_id}",
    response_model=BaseResponse[None],
    summary="Delete a character and all its references and assets",
)
async def delete_character_endpoint(
    story_id: UUID,
    character_id: UUID,
    actor: ActorDep,
    session: SessionDep,
    storage: StorageDep,
) -> BaseResponse[None]:
    """Delete a character and cascade-delete its references, relationships, and assets."""
    try:
        story = await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
        char = await get_owned_character(session, character_id, actor.owner_id)  # type: ignore[arg-type]
        if char.story_id != story.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Character not found in this story",
            )
        await delete_character_cascade(session, storage, char)
        return BaseResponse(detail="Character deleted", data=None)
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)
