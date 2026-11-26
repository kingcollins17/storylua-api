"""REST endpoints for arcs, chapters, and scenes."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, status
from sqlmodel import select

from app.core.deps import (
    ActorDep,
    SessionDep,
    get_owned_chapter,
    get_owned_scene,
    get_owned_story,
)
from app.core.models.enums import ApprovalStatus, SceneStatus
from app.core.models.narrative import Chapter, Scene, StoryArc
from app.features.narrative.schemas import (
    ArcCreate,
    ArcRead,
    ChapterCreate,
    ChapterRead,
    ChapterUpdate,
    SceneCreate,
    SceneRead,
    SceneUpdate,
)

outline_router = APIRouter(prefix="/stories/{story_id}/outline", tags=["narrative"])


@outline_router.get("", response_model=list[ArcRead], summary="Get story arcs / outline")
async def api_list_arcs(
    story_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> list[ArcRead]:
    await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    result = await session.exec(
        select(StoryArc)
        .where(StoryArc.story_id == story_id)
        .order_by(StoryArc.sort_order)
    )
    return [ArcRead.model_validate(a) for a in result.all()]


@outline_router.post(
    "",
    response_model=ArcRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a story arc",
)
async def api_create_arc(
    story_id: UUID,
    payload: ArcCreate,
    actor: ActorDep,
    session: SessionDep,
) -> ArcRead:
    await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    arc = StoryArc(
        story_id=story_id,
        title=payload.title,
        arc_type=payload.arc_type,
        description=payload.description,
        beginning=payload.beginning or {},
        middle=payload.middle or {},
        ending=payload.ending or {},
    )
    session.add(arc)
    await session.commit()
    await session.refresh(arc)
    return ArcRead.model_validate(arc)


chapters_router = APIRouter(prefix="/stories/{story_id}/chapters", tags=["narrative"])


@chapters_router.post(
    "",
    response_model=ChapterRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a chapter",
)
async def api_create_chapter(
    story_id: UUID,
    payload: ChapterCreate,
    actor: ActorDep,
    session: SessionDep,
) -> ChapterRead:
    await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    ch = Chapter(
        story_id=story_id,
        title=payload.title,
        chapter_number=payload.chapter_number,
        arc_id=payload.arc_id,
        synopsis=payload.synopsis,
        opening_hook=payload.opening_hook,
        closing_hook=payload.closing_hook,
    )
    session.add(ch)
    await session.commit()
    await session.refresh(ch)
    return ChapterRead.model_validate(ch)


@chapters_router.get("", response_model=list[ChapterRead], summary="List chapters")
async def api_list_chapters(
    story_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> list[ChapterRead]:
    await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    result = await session.exec(
        select(Chapter)
        .where(Chapter.story_id == story_id)
        .order_by(Chapter.chapter_number)
    )
    return [ChapterRead.model_validate(c) for c in result.all()]


chapter_detail_router = APIRouter(prefix="/chapters/{chapter_id}", tags=["narrative"])


@chapter_detail_router.get("", response_model=ChapterRead, summary="Get a chapter")
async def api_get_chapter(
    chapter_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> ChapterRead:
    ch = await get_owned_chapter(session, chapter_id, actor.owner_id)  # type: ignore[arg-type]
    return ChapterRead.model_validate(ch)


@chapter_detail_router.patch("", response_model=ChapterRead, summary="Update a chapter")
async def api_update_chapter(
    chapter_id: UUID,
    payload: ChapterUpdate,
    actor: ActorDep,
    session: SessionDep,
) -> ChapterRead:
    ch = await get_owned_chapter(session, chapter_id, actor.owner_id)  # type: ignore[arg-type]
    for key, value in payload.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(ch, key, value)
    session.add(ch)
    await session.commit()
    await session.refresh(ch)
    return ChapterRead.model_validate(ch)


@chapter_detail_router.delete("", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a chapter")
async def api_delete_chapter(
    chapter_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> None:
    ch = await get_owned_chapter(session, chapter_id, actor.owner_id)  # type: ignore[arg-type]
    await session.delete(ch)
    await session.commit()


scenes_router = APIRouter(prefix="/chapters/{chapter_id}/scenes", tags=["narrative"])


@scenes_router.post(
    "",
    response_model=SceneRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a scene",
)
async def api_create_scene(
    chapter_id: UUID,
    payload: SceneCreate,
    actor: ActorDep,
    session: SessionDep,
) -> SceneRead:
    await get_owned_chapter(session, chapter_id, actor.owner_id)  # type: ignore[arg-type]
    sc = Scene(
        chapter_id=chapter_id,
        title=payload.title,
        scene_number=payload.scene_number,
        synopsis=payload.synopsis,
        location_id=payload.location_id,
        content=payload.content or {},
        emotional_tone=payload.emotional_tone,
        continuity_notes=payload.continuity_notes,
    )
    session.add(sc)
    await session.commit()
    await session.refresh(sc)
    return SceneRead.model_validate(sc)


@scenes_router.get("", response_model=list[SceneRead], summary="List scenes for a chapter")
async def api_list_scenes(
    chapter_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> list[SceneRead]:
    await get_owned_chapter(session, chapter_id, actor.owner_id)  # type: ignore[arg-type]
    result = await session.exec(
        select(Scene)
        .where(Scene.chapter_id == chapter_id)
        .order_by(Scene.scene_number)
    )
    return [SceneRead.model_validate(s) for s in result.all()]


scene_detail_router = APIRouter(prefix="/scenes/{scene_id}", tags=["narrative"])


@scene_detail_router.get("", response_model=SceneRead, summary="Get a scene")
async def api_get_scene(
    scene_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> SceneRead:
    sc = await get_owned_scene(session, scene_id, actor.owner_id)  # type: ignore[arg-type]
    return SceneRead.model_validate(sc)


@scene_detail_router.patch("", response_model=SceneRead, summary="Update a scene")
async def api_update_scene(
    scene_id: UUID,
    payload: SceneUpdate,
    actor: ActorDep,
    session: SessionDep,
) -> SceneRead:
    sc = await get_owned_scene(session, scene_id, actor.owner_id)  # type: ignore[arg-type]
    for key, value in payload.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(sc, key, value)
    session.add(sc)
    await session.commit()
    await session.refresh(sc)
    return SceneRead.model_validate(sc)


@scene_detail_router.post("/approve", response_model=SceneRead, summary="Approve a scene")
async def api_approve_scene(
    scene_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> SceneRead:
    sc = await get_owned_scene(session, scene_id, actor.owner_id)  # type: ignore[arg-type]
    sc.status = SceneStatus.APPROVED
    sc.approval_status = ApprovalStatus.APPROVED
    session.add(sc)
    await session.commit()
    await session.refresh(sc)
    return SceneRead.model_validate(sc)

