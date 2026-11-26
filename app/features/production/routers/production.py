"""REST endpoints for storyboards, panels, dialogue, pages, and exports."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from sqlmodel import select

from app.core.deps import (
    ActorDep,
    SessionDep,
    get_owned_chapter,
    get_owned_panel,
    get_owned_scene,
    get_owned_story,
)
from app.core.models.enums import ApprovalStatus, PanelStatus
from app.core.models.production import (
    ComicExport,
    ComicPage,
    ComicPanel,
    PanelDialogue,
    Storyboard,
    StoryboardPanel,
)
from app.features.production.schemas import (
    ComicPageRead,
    ComicPanelRead,
    ExportCreate,
    ExportRead,
    PanelDialogueCreate,
    PanelDialogueRead,
    StoryboardPanelCreate,
    StoryboardPanelRead,
    StoryboardRead,
)

storyboard_router = APIRouter(prefix="/scenes/{scene_id}/storyboard", tags=["production"])


@storyboard_router.get("", response_model=StoryboardRead, summary="Get the current storyboard for a scene")
async def api_get_storyboard(
    scene_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> StoryboardRead:
    await get_owned_scene(session, scene_id, actor.owner_id)  # type: ignore[arg-type]
    result = await session.exec(
        select(Storyboard)
        .where(Storyboard.scene_id == scene_id, Storyboard.is_current.is_(True))  # type: ignore[union-attr]
        .order_by(Storyboard.version.desc())  # type: ignore[union-attr]
        .limit(1)
    )
    sb = result.first()
    if sb is None:
        raise HTTPException(404, "No storyboard found for this scene")
    return StoryboardRead.model_validate(sb)


@storyboard_router.post(
    "/panels",
    response_model=StoryboardPanelRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a panel specification to the storyboard",
)
async def api_add_storyboard_panel(
    scene_id: UUID,
    payload: StoryboardPanelCreate,
    actor: ActorDep,
    session: SessionDep,
) -> StoryboardPanelRead:
    await get_owned_scene(session, scene_id, actor.owner_id)  # type: ignore[arg-type]
    result = await session.exec(
        select(Storyboard)
        .where(Storyboard.scene_id == scene_id, Storyboard.is_current.is_(True))  # type: ignore[union-attr]
        .order_by(Storyboard.version.desc())  # type: ignore[union-attr]
        .limit(1)
    )
    sb = result.first()
    if sb is None:
        sb = Storyboard(scene_id=scene_id, version=1)
        session.add(sb)
        await session.commit()
        await session.refresh(sb)

    panel = StoryboardPanel(
        storyboard_id=sb.id,
        panel_number=payload.panel_number,
        description=payload.description,
        camera_angle=payload.camera_angle,
        camera_distance=payload.camera_distance,
        composition=payload.composition or {},
        characters_present=payload.characters_present or [],
        actions=payload.actions or [],
        expressions=payload.expressions or {},
        dialogue=payload.dialogue or [],
        continuity_notes=payload.continuity_notes,
    )
    session.add(panel)
    await session.commit()
    await session.refresh(panel)
    return StoryboardPanelRead.model_validate(panel)


@storyboard_router.get(
    "/panels",
    response_model=list[StoryboardPanelRead],
    summary="List storyboard panels",
)
async def api_list_storyboard_panels(
    scene_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> list[StoryboardPanelRead]:
    await get_owned_scene(session, scene_id, actor.owner_id)  # type: ignore[arg-type]
    sb_result = await session.exec(
        select(Storyboard)
        .where(Storyboard.scene_id == scene_id, Storyboard.is_current.is_(True))  # type: ignore[union-attr]
        .order_by(Storyboard.version.desc())  # type: ignore[union-attr]
        .limit(1)
    )
    sb = sb_result.first()
    if sb is None:
        return []
    panels_result = await session.exec(
        select(StoryboardPanel)
        .where(StoryboardPanel.storyboard_id == sb.id)
        .order_by(StoryboardPanel.panel_number)
    )
    return [StoryboardPanelRead.model_validate(p) for p in panels_result.all()]


scene_panels_router = APIRouter(prefix="/scenes/{scene_id}/panels", tags=["production"])


@scene_panels_router.get(
    "",
    response_model=list[ComicPanelRead],
    summary="List comic panels for a scene",
)
async def api_list_panels(
    scene_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> list[ComicPanelRead]:
    await get_owned_scene(session, scene_id, actor.owner_id)  # type: ignore[arg-type]
    result = await session.exec(
        select(ComicPanel)
        .where(ComicPanel.scene_id == scene_id)
        .order_by(ComicPanel.panel_number)
    )
    return [ComicPanelRead.model_validate(p) for p in result.all()]


panel_detail_router = APIRouter(prefix="/panels/{panel_id}", tags=["production"])


@panel_detail_router.get("", response_model=ComicPanelRead, summary="Get a comic panel")
async def api_get_panel(
    panel_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> ComicPanelRead:
    panel = await get_owned_panel(session, panel_id, actor.owner_id)  # type: ignore[arg-type]
    return ComicPanelRead.model_validate(panel)


@panel_detail_router.post("/approve", response_model=ComicPanelRead, summary="Approve a panel")
async def api_approve_panel(
    panel_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> ComicPanelRead:
    panel = await get_owned_panel(session, panel_id, actor.owner_id)  # type: ignore[arg-type]
    panel.status = PanelStatus.APPROVED
    panel.approval_status = ApprovalStatus.APPROVED
    session.add(panel)
    await session.commit()
    await session.refresh(panel)
    return ComicPanelRead.model_validate(panel)


@panel_detail_router.post(
    "/dialogue",
    response_model=PanelDialogueRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add dialogue to a panel",
)
async def api_add_dialogue(
    panel_id: UUID,
    payload: PanelDialogueCreate,
    actor: ActorDep,
    session: SessionDep,
) -> PanelDialogueRead:
    await get_owned_panel(session, panel_id, actor.owner_id)  # type: ignore[arg-type]
    dlg = PanelDialogue(
        panel_id=panel_id,
        character_id=payload.character_id,
        dialogue_type=payload.dialogue_type,
        text=payload.text,
        sequence_number=payload.sequence_number,
        bubble_style=payload.bubble_style,
        position=payload.position or {},
        style=payload.style or {},
    )
    session.add(dlg)
    await session.commit()
    await session.refresh(dlg)
    return PanelDialogueRead.model_validate(dlg)


@panel_detail_router.get(
    "/dialogue",
    response_model=list[PanelDialogueRead],
    summary="List dialogue for a panel",
)
async def api_list_dialogue(
    panel_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> list[PanelDialogueRead]:
    await get_owned_panel(session, panel_id, actor.owner_id)  # type: ignore[arg-type]
    result = await session.exec(
        select(PanelDialogue)
        .where(PanelDialogue.panel_id == panel_id)
        .order_by(PanelDialogue.sequence_number)
    )
    return [PanelDialogueRead.model_validate(d) for d in result.all()]


pages_router = APIRouter(prefix="/chapters/{chapter_id}/pages", tags=["production"])


@pages_router.get("", response_model=list[ComicPageRead], summary="List pages for a chapter")
async def api_list_pages(
    chapter_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> list[ComicPageRead]:
    await get_owned_chapter(session, chapter_id, actor.owner_id)  # type: ignore[arg-type]
    result = await session.exec(
        select(ComicPage)
        .where(ComicPage.chapter_id == chapter_id)
        .order_by(ComicPage.page_number)
    )
    return [ComicPageRead.model_validate(p) for p in result.all()]


exports_router = APIRouter(prefix="/stories/{story_id}/exports", tags=["production"])


@exports_router.post(
    "",
    response_model=ExportRead,
    status_code=status.HTTP_201_CREATED,
    summary="Request a comic export",
)
async def api_create_export(
    story_id: UUID,
    payload: ExportCreate,
    actor: ActorDep,
    session: SessionDep,
) -> ExportRead:
    await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    exp = ComicExport(
        story_id=story_id,
        user_id=actor.owner_id,  # type: ignore[arg-type]
        format=payload.format,
        export_settings=payload.export_settings or {},
    )
    session.add(exp)
    await session.commit()
    await session.refresh(exp)
    return ExportRead.model_validate(exp)


@exports_router.get("", response_model=list[ExportRead], summary="List exports for a story")
async def api_list_exports(
    story_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> list[ExportRead]:
    await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    result = await session.exec(
        select(ComicExport)
        .where(ComicExport.story_id == story_id)
        .order_by(ComicExport.created_at.desc())  # type: ignore[union-attr]
    )
    return [ExportRead.model_validate(e) for e in result.all()]


export_detail_router = APIRouter(prefix="/exports/{export_id}", tags=["production"])


@export_detail_router.get("", response_model=ExportRead, summary="Get an export")
async def api_get_export(
    export_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> ExportRead:
    exp = await session.get(ComicExport, export_id)
    if exp is None or exp.user_id != actor.owner_id:
        raise HTTPException(404, "Export not found")
    return ExportRead.model_validate(exp)

