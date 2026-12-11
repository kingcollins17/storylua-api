"""Service helpers for loading a Story with all its sub-parts."""

from __future__ import annotations

import logging
import math
from typing import Any
from uuid import UUID

from sqlalchemy import func, or_
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.database import async_session_factory
from app.core.models.asset import AIJob, Asset, PageAsset
from app.core.models.base import utc_now
from app.core.models.character import Character, CharacterReference, CharacterRelationship
from app.core.models.discovery import (
    ConversationMessage,
    StoryConcept,
    StoryConversation,
    StoryDecision,
)
from app.core.models.enums import AssetType, JobStatus
from app.core.models.narrative import Chapter, Scene, StoryArc
from app.core.models.production import (
    ComicPage,
    ComicPanel,
    PanelDialogue,
    Storyboard,
    StoryboardPanel,
)
from app.core.models.story import Story
from app.core.models.world import World, WorldLocation, WorldLore
from app.core.schemas import PaginatedData
from app.core.services.image_gen import ImageGenService
from app.core.services.storage import StorageService

logger = logging.getLogger(__name__)
from app.features.stories.schemas import (
    ArcRead,
    ChapterFull,
    CharacterRead,
    CharacterReferenceRead,
    CharacterRelationshipRead,
    ComicPageFull,
    ComicPanelRead,
    ConceptRead,
    ConversationMessageRead,
    DecisionRead,
    LocationRead,
    LoreRead,
    PanelDialogueRead,
    SceneRead,
    StoryFull,
    StoryRead,
    WorldFull,
)


async def _load_comic_page_full(
    session: AsyncSession,
    page_row: ComicPage,
) -> ComicPageFull:
    """Load a ComicPage with its ordered panels, dialogue, and rendered asset URL."""
    panels_res = await session.exec(
        select(ComicPanel)
        .where(ComicPanel.page_id == page_row.id)
        .order_by(ComicPanel.panel_number)
    )
    panel_reads: list[ComicPanelRead] = []
    for p in panels_res.all():
        dlg_res = await session.exec(
            select(PanelDialogue)
            .where(PanelDialogue.panel_id == p.id)
            .order_by(PanelDialogue.sequence_number)
        )
        panel_read = ComicPanelRead.model_validate(p)
        panel_reads.append(
            panel_read.model_copy(
                update={"dialogue": [PanelDialogueRead.model_validate(d) for d in dlg_res.all()]}
            )
        )

    rendered_url: str | None = None
    if page_row.rendered_asset_id is not None:
        asset = await session.get(Asset, page_row.rendered_asset_id)
        if asset is not None:
            rendered_url = asset.asset_url

    return ComicPageFull(
        id=page_row.id,
        scene_id=page_row.scene_id,
        chapter_id=page_row.chapter_id,
        page_number=page_row.page_number,
        page_layout=page_row.page_layout,
        generation_prompt=page_row.generation_prompt,
        rendered_asset_id=page_row.rendered_asset_id,
        rendered_asset_url=rendered_url,
        status=page_row.status,
        revision_number=page_row.revision_number,
        panels=panel_reads,
        created_at=page_row.created_at,
        updated_at=page_row.updated_at,
    )


async def load_story_full(session: AsyncSession, story: Story) -> StoryFull:
    """Load a Story and all its related sub-parts into a StoryFull schema."""
    concept_res = await session.exec(
        select(StoryConcept)
        .where(StoryConcept.story_id == story.id, StoryConcept.is_current.is_(True))  # type: ignore[union-attr]
        .order_by(StoryConcept.version.desc())  # type: ignore[union-attr]
        .limit(1)
    )
    concept_row = concept_res.first()
    concept = ConceptRead.model_validate(concept_row) if concept_row else None

    chars_res = await session.exec(
        select(Character)
        .where(Character.story_id == story.id)
        .order_by(Character.sort_order, Character.created_at)
    )
    characters: list[CharacterRead] = []
    for c in chars_res.all():
        refs_res = await session.exec(
            select(CharacterReference)
            .where(CharacterReference.character_id == c.id)
            .order_by(CharacterReference.created_at)
        )
        ref_reads: list[CharacterReferenceRead] = []
        for ref in refs_res.all():
            asset = await session.get(Asset, ref.asset_id)
            ref_read = CharacterReferenceRead.model_validate(ref)
            ref_reads.append(
                ref_read.model_copy(update={"asset_url": asset.asset_url if asset else None})
            )
        char_read = CharacterRead.model_validate(c)
        characters.append(char_read.model_copy(update={"references": ref_reads}))

    rels_res = await session.exec(
        select(CharacterRelationship)
        .where(CharacterRelationship.story_id == story.id)
        .order_by(CharacterRelationship.created_at)
    )
    relationships = [CharacterRelationshipRead.model_validate(r) for r in rels_res.all()]

    world_res = await session.exec(select(World).where(World.story_id == story.id))
    world_row = world_res.first()
    world: WorldFull | None = None
    if world_row is not None:
        locs_res = await session.exec(
            select(WorldLocation)
            .where(WorldLocation.world_id == world_row.id)
            .order_by(WorldLocation.created_at)
        )
        lore_res = await session.exec(
            select(WorldLore)
            .where(WorldLore.world_id == world_row.id)
            .order_by(WorldLore.created_at)
        )
        world = WorldFull(
            id=world_row.id,
            story_id=world_row.story_id,
            name=world_row.name,
            description=world_row.description,
            world_type=world_row.world_type,
            rules=world_row.rules,
            history=world_row.history,
            culture=world_row.culture,
            technology=world_row.technology,
            locations=[LocationRead.model_validate(l) for l in locs_res.all()],
            lore=[LoreRead.model_validate(e) for e in lore_res.all()],
            created_at=world_row.created_at,
            updated_at=world_row.updated_at,
        )

    arcs_res = await session.exec(
        select(StoryArc)
        .where(StoryArc.story_id == story.id)
        .order_by(StoryArc.sort_order, StoryArc.created_at)
    )
    arcs = [ArcRead.model_validate(a) for a in arcs_res.all()]

    chapters_res = await session.exec(
        select(Chapter)
        .where(Chapter.story_id == story.id)
        .order_by(Chapter.chapter_number)
    )
    chapters: list[ChapterFull] = []
    for ch in chapters_res.all():
        scenes_res = await session.exec(
            select(Scene)
            .where(Scene.chapter_id == ch.id)
            .order_by(Scene.scene_number)
        )
        scene_reads: list[SceneRead] = []
        for s in scenes_res.all():
            page_res = await session.exec(
                select(ComicPage).where(ComicPage.scene_id == s.id)
            )
            page_row = page_res.first()
            page_full: ComicPageFull | None = (
                await _load_comic_page_full(session, page_row) if page_row is not None else None
            )
            base_scene = SceneRead.model_validate(s)
            scene_reads.append(base_scene.model_copy(update={"page": page_full}))

        chapters.append(
            ChapterFull(
                id=ch.id,
                story_id=ch.story_id,
                arc_id=ch.arc_id,
                title=ch.title,
                chapter_number=ch.chapter_number,
                synopsis=ch.synopsis,
                opening_hook=ch.opening_hook,
                closing_hook=ch.closing_hook,
                status=ch.status,
                approval_status=ch.approval_status,
                scenes=scene_reads,
                created_at=ch.created_at,
                updated_at=ch.updated_at,
            )
        )

    decisions_res = await session.exec(
        select(StoryDecision)
        .where(StoryDecision.story_id == story.id)
        .order_by(StoryDecision.created_at)
    )
    decisions = [DecisionRead.model_validate(d) for d in decisions_res.all()]

    base = StoryRead.model_validate(story)
    return StoryFull(
        **base.model_dump(),
        concept=concept,
        characters=characters,
        relationships=relationships,
        world=world,
        arcs=arcs,
        chapters=chapters,
        decisions=decisions,
    )


async def load_story_messages(
    session: AsyncSession,
    story_id: UUID,
    *,
    page: int = 1,
    per_page: int = 20,
) -> PaginatedData[ConversationMessageRead]:
    """Load paginated conversation history for a story."""
    conv_res = await session.exec(
        select(StoryConversation)
        .where(
            StoryConversation.story_id == story_id,
            StoryConversation.is_active.is_(True),  # type: ignore[union-attr]
        )
        .order_by(StoryConversation.created_at.desc())  # type: ignore[union-attr]
        .limit(1)
    )
    conv = conv_res.first()
    if conv is None:
        return PaginatedData(items=[], page=page, per_page=per_page, total=0, total_pages=0)

    count_res = await session.exec(
        select(func.count()).select_from(ConversationMessage).where(
            ConversationMessage.conversation_id == conv.id
        )
    )
    total = int(count_res.one())
    total_pages = math.ceil(total / per_page) if total else 0
    offset = (page - 1) * per_page

    msgs_res = await session.exec(
        select(ConversationMessage)
        .where(ConversationMessage.conversation_id == conv.id)
        .order_by(ConversationMessage.sequence_number)
        .offset(offset)
        .limit(per_page)
    )
    items = [ConversationMessageRead.model_validate(m) for m in msgs_res.all()]
    return PaginatedData(
        items=items,
        page=page,
        per_page=per_page,
        total=total,
        total_pages=total_pages,
    )


def build_character_reference_prompt(
    story: Story,
    char: Character,
    *,
    prompt_override: str | None = None,
    view_type: str = "portrait",
) -> str:
    """Build a descriptive image generation prompt for a character reference."""
    if prompt_override and prompt_override.strip():
        return prompt_override.strip()

    parts = [f"Character {view_type} reference sheet for {char.name}"]
    if char.age is not None:
        parts.append(f"age {char.age}")
    if char.short_description:
        parts.append(char.short_description)
    if char.appearance:
        appearance_desc = ", ".join(f"{k}: {v}" for k, v in char.appearance.items())
        parts.append(f"appearance: {appearance_desc}")
    if story.art_style:
        parts.append(f"art style: {story.art_style}")
    parts.append("clean background, consistent character design, high detail")
    return ", ".join(parts)


async def generate_and_link_character_reference(
    session: AsyncSession,
    image_gen: ImageGenService,
    storage: StorageService,
    story: Story,
    char: Character,
    *,
    prompt_override: str | None = None,
    view_type: str = "portrait",
    steps: int = 4,
    is_canonical: bool = True,
) -> CharacterReferenceRead:
    """Generate a character reference image, upload to R2, create Asset + CharacterReference."""
    prompt = build_character_reference_prompt(
        story, char, prompt_override=prompt_override, view_type=view_type
    )
    generated = await image_gen.generate_image(prompt, steps=steps)
    ext = "png" if "png" in generated.content_type else "jpg"
    uploaded = await storage.upload_generated_image(
        generated.data,
        prefix=f"stories/{story.id}/characters/{char.id}",
        extension=ext,
        content_type=generated.content_type,
    )

    asset = Asset(
        story_id=story.id,
        owner_id=story.owner_id,
        asset_type=AssetType.CHARACTER_REFERENCE,
        storage_provider="r2",
        storage_key=uploaded.key,
        asset_url=uploaded.public_url,
        mime_type=generated.content_type,
        file_size=uploaded.size_bytes,
        metadata_json={"model": generated.model, "prompt": prompt},
    )
    session.add(asset)
    await session.flush()

    if is_canonical:
        existing_refs = await session.exec(
            select(CharacterReference).where(
                CharacterReference.character_id == char.id,
                CharacterReference.is_canonical.is_(True),  # type: ignore[union-attr]
            )
        )
        for existing in existing_refs.all():
            existing.is_canonical = False
            session.add(existing)

    ref = CharacterReference(
        character_id=char.id,
        asset_id=asset.id,
        view_type=view_type,
        is_canonical=is_canonical,
        generation_metadata={"model": generated.model, "prompt": prompt},
    )
    session.add(ref)
    await session.commit()
    await session.refresh(ref)

    ref_read = CharacterReferenceRead.model_validate(ref)
    return ref_read.model_copy(update={"asset_url": asset.asset_url})


async def run_character_reference_job(
    job_id: UUID,
    story_id: UUID,
    character_id: UUID,
    *,
    prompt_override: str | None = None,
    view_type: str = "portrait",
    steps: int = 4,
    is_canonical: bool = True,
    image_gen: ImageGenService | None = None,
    storage: StorageService | None = None,
    session_factory: Any = async_session_factory,
) -> None:
    """Background task that generates a character reference image and updates its AIJob."""
    img_svc = image_gen or ImageGenService()
    stg_svc = storage or StorageService()

    async with session_factory() as session:
        job = await session.get(AIJob, job_id)
        if job is None:
            return
        job.status = JobStatus.RUNNING
        job.started_at = utc_now()
        session.add(job)
        await session.commit()

        try:
            story = await session.get(Story, story_id)
            char = await session.get(Character, character_id)
            if story is None or char is None:
                raise ValueError("Story or Character not found")

            ref_read = await generate_and_link_character_reference(
                session,
                img_svc,
                stg_svc,
                story,
                char,
                prompt_override=prompt_override,
                view_type=view_type,
                steps=steps,
                is_canonical=is_canonical,
            )
            job.status = JobStatus.SUCCEEDED
            job.completed_at = utc_now()
            job.output_payload = {
                "reference_id": str(ref_read.id),
                "asset_id": str(ref_read.asset_id),
                "asset_url": ref_read.asset_url,
            }
            session.add(job)
            await session.commit()
        except Exception as exc:
            job.status = JobStatus.FAILED
            job.completed_at = utc_now()
            job.error_message = str(exc)
            session.add(job)
            await session.commit()


def build_comic_page_prompt(
    story: Story,
    page: ComicPageFull,
    characters: list[Character],
    *,
    prompt_override: str | None = None,
) -> str:
    """Build a unified multi-panel comic page prompt from the page and all its panels."""
    if prompt_override and prompt_override.strip():
        return prompt_override.strip()

    parts = [f"Comic book page {page.page_number} with {len(page.panels)} panels"]
    if story.art_style:
        parts.append(f"art style: {story.art_style}")
    if page.page_layout:
        parts.append(f"layout: {page.page_layout}")

    if characters:
        char_specs = []
        for c in characters:
            spec = c.name
            if c.appearance:
                app_str = ", ".join(f"{k}: {v}" for k, v in c.appearance.items())
                spec += f" ({app_str})"
            elif c.short_description:
                spec += f" ({c.short_description})"
            char_specs.append(spec)
        parts.append("characters: " + "; ".join(char_specs))

    for panel in page.panels:
        p_parts = [f"Panel {panel.panel_number}: {panel.description}"]
        if panel.camera_angle:
            p_parts.append(f"angle: {panel.camera_angle}")
        if panel.camera_distance:
            p_parts.append(f"shot: {panel.camera_distance}")
        if panel.actions:
            p_parts.append("actions: " + ", ".join(panel.actions))
        if panel.dialogue:
            dlg_str = " | ".join(f"{d.dialogue_type}: '{d.text}'" for d in panel.dialogue)
            p_parts.append(f"dialogue: {dlg_str}")
        parts.append(". ".join(p_parts))

    parts.append("clean panel borders, cohesive sequential comic art")
    return "\n".join(parts)


async def _collect_scene_character_references(
    session: AsyncSession,
    storage: StorageService,
    page: ComicPageFull,
    characters: list[Character],
    *,
    max_refs: int = ImageGenService.MAX_REFERENCE_IMAGES,
) -> tuple[list[bytes], list[str]]:
    """Fetch up to *max_refs* canonical character reference images for the scene/page."""
    if not characters:
        return [], []

    tokens: set[str] = set()
    dialogue_char_ids: set[UUID] = set()
    for panel in page.panels:
        for entry in panel.characters_present:
            if entry and entry.strip():
                tokens.add(entry.strip().lower())
        for dlg in panel.dialogue:
            if dlg.character_id is not None:
                dialogue_char_ids.add(dlg.character_id)

    matched = [
        c
        for c in characters
        if c.id in dialogue_char_ids
        or str(c.id).lower() in tokens
        or c.name.strip().lower() in tokens
    ]
    target_chars = matched if matched else characters

    ref_images: list[bytes] = []
    ref_labels: list[str] = []
    for char in target_chars:
        if len(ref_images) >= max_refs:
            break
        refs_res = await session.exec(
            select(CharacterReference)
            .where(CharacterReference.character_id == char.id)
            .order_by(
                CharacterReference.is_canonical.desc(),  # type: ignore[attr-defined]
                CharacterReference.created_at.desc(),  # type: ignore[attr-defined]
            )
            .limit(1)
        )
        ref = refs_res.first()
        if ref is None:
            continue
        asset = await session.get(Asset, ref.asset_id)
        if asset is None or not asset.storage_key:
            continue
        try:
            img_bytes = await storage.download_bytes(asset.storage_key)
        except Exception as exc:
            logger.warning(
                "Skipping character reference asset %s for character %s: %s",
                asset.id,
                char.id,
                exc,
            )
            continue
        if not img_bytes:
            continue
        idx = len(ref_images)
        ref_images.append(img_bytes)
        ref_labels.append(f"input_image_{idx} is {char.name}")

    return ref_images, ref_labels


async def generate_and_link_comic_page_image(
    session: AsyncSession,
    image_gen: ImageGenService,
    storage: StorageService,
    story: Story,
    page: ComicPage,
    *,
    prompt_override: str | None = None,
    steps: int = 4,
) -> ComicPageFull:
    """Generate a single image for a ComicPage (including all its panels) and link it 1-to-1."""
    page_full = await _load_comic_page_full(session, page)
    if not page_full.panels and not (prompt_override and prompt_override.strip()):
        raise ValueError("Cannot render a comic page with no panels.")

    chars_res = await session.exec(select(Character).where(Character.story_id == story.id))
    characters = list(chars_res.all())

    ref_images, ref_labels = await _collect_scene_character_references(
        session, storage, page_full, characters
    )

    prompt = build_comic_page_prompt(
        story, page_full, characters, prompt_override=prompt_override
    )
    if ref_labels:
        prompt = (
            f"{prompt}\nCharacter visual references: {'; '.join(ref_labels)}. "
            "Maintain consistent character appearance from these references."
        )

    generated = await image_gen.generate_image(
        prompt,
        steps=steps,
        reference_images=ref_images or None,
    )
    ext = "png" if "png" in generated.content_type else "jpg"
    uploaded = await storage.upload_generated_image(
        generated.data,
        prefix=f"stories/{story.id}/pages/{page.id}",
        extension=ext,
        content_type=generated.content_type,
    )

    asset = Asset(
        story_id=story.id,
        owner_id=story.owner_id,
        asset_type=AssetType.PAGE_IMAGE,
        storage_provider="r2",
        storage_key=uploaded.key,
        asset_url=uploaded.public_url,
        mime_type=generated.content_type,
        file_size=uploaded.size_bytes,
        metadata_json={"model": generated.model, "prompt": prompt},
    )
    session.add(asset)
    await session.flush()

    existing_pa_res = await session.exec(
        select(PageAsset).where(PageAsset.page_id == page.id)
    )
    existing_pa = existing_pa_res.first()
    if existing_pa is None:
        session.add(PageAsset(page_id=page.id, asset_id=asset.id))
    else:
        existing_pa.asset_id = asset.id
        session.add(existing_pa)

    page.generation_prompt = prompt
    page.rendered_asset_id = asset.id
    page.status = "rendered"
    page.revision_number += 1
    session.add(page)
    await session.commit()
    await session.refresh(page)

    return await _load_comic_page_full(session, page)


async def run_comic_page_image_job(
    job_id: UUID,
    story_id: UUID,
    page_id: UUID,
    *,
    prompt_override: str | None = None,
    steps: int = 4,
    image_gen: ImageGenService | None = None,
    storage: StorageService | None = None,
    session_factory: Any = async_session_factory,
) -> None:
    """Background task that renders a comic page image and updates its AIJob."""
    img_svc = image_gen or ImageGenService()
    stg_svc = storage or StorageService()

    async with session_factory() as session:
        job = await session.get(AIJob, job_id)
        if job is None:
            return
        job.status = JobStatus.RUNNING
        job.started_at = utc_now()
        session.add(job)
        await session.commit()

        try:
            story = await session.get(Story, story_id)
            page = await session.get(ComicPage, page_id)
            if story is None or page is None:
                raise ValueError("Story or ComicPage not found")

            page_full = await generate_and_link_comic_page_image(
                session,
                img_svc,
                stg_svc,
                story,
                page,
                prompt_override=prompt_override,
                steps=steps,
            )
            job.status = JobStatus.SUCCEEDED
            job.completed_at = utc_now()
            job.output_payload = {
                "page_id": str(page_full.id),
                "asset_id": str(page_full.rendered_asset_id),
                "asset_url": page_full.rendered_asset_url,
            }
            session.add(job)
            await session.commit()
        except Exception as exc:
            job.status = JobStatus.FAILED
            job.completed_at = utc_now()
            job.error_message = str(exc)
            session.add(job)
            await session.commit()


async def _delete_assets(
    session: AsyncSession,
    storage: StorageService | None,
    asset_ids: set[UUID],
) -> None:
    """Delete Asset rows and best-effort delete their backing R2 objects."""
    for asset_id in asset_ids:
        asset = await session.get(Asset, asset_id)
        if asset is None:
            continue
        if storage is not None and asset.storage_key:
            try:
                await storage.delete_object(asset.storage_key)
            except Exception as exc:
                logger.warning(
                    "Failed to delete R2 object '%s' for asset %s: %s",
                    asset.storage_key,
                    asset.id,
                    exc,
                )
        await session.delete(asset)


async def delete_scene_cascade(
    session: AsyncSession,
    storage: StorageService | None,
    scene: Scene,
    *,
    commit: bool = True,
) -> None:
    """Delete a Scene and all associated ComicPage, ComicPanel, PanelDialogue, Storyboard, and Asset rows."""
    asset_ids: set[UUID] = set()

    pages_res = await session.exec(select(ComicPage).where(ComicPage.scene_id == scene.id))
    for page in pages_res.all():
        if page.rendered_asset_id is not None:
            asset_ids.add(page.rendered_asset_id)

        pa_res = await session.exec(select(PageAsset).where(PageAsset.page_id == page.id))
        for pa in pa_res.all():
            asset_ids.add(pa.asset_id)
            await session.delete(pa)

        panels_res = await session.exec(select(ComicPanel).where(ComicPanel.page_id == page.id))
        for panel in panels_res.all():
            dlg_res = await session.exec(
                select(PanelDialogue).where(PanelDialogue.panel_id == panel.id)
            )
            for dlg in dlg_res.all():
                await session.delete(dlg)
            await session.delete(panel)

        page.rendered_asset_id = None
        await session.delete(page)

    sb_res = await session.exec(select(Storyboard).where(Storyboard.scene_id == scene.id))
    for sb in sb_res.all():
        sbp_res = await session.exec(
            select(StoryboardPanel).where(StoryboardPanel.storyboard_id == sb.id)
        )
        for sbp in sbp_res.all():
            await session.delete(sbp)
        await session.delete(sb)

    await session.flush()
    await _delete_assets(session, storage, asset_ids)
    await session.delete(scene)
    if commit:
        await session.commit()
    else:
        await session.flush()


async def delete_character_cascade(
    session: AsyncSession,
    storage: StorageService | None,
    char: Character,
    *,
    commit: bool = True,
) -> None:
    """Delete a Character along with its CharacterReference, Asset, and relationship rows."""
    asset_ids: set[UUID] = set()

    refs_res = await session.exec(
        select(CharacterReference).where(CharacterReference.character_id == char.id)
    )
    for ref in refs_res.all():
        asset_ids.add(ref.asset_id)
        await session.delete(ref)

    rels_res = await session.exec(
        select(CharacterRelationship).where(
            or_(
                CharacterRelationship.character_a_id == char.id,  # type: ignore[arg-type]
                CharacterRelationship.character_b_id == char.id,  # type: ignore[arg-type]
            )
        )
    )
    for rel in rels_res.all():
        await session.delete(rel)

    dlg_res = await session.exec(
        select(PanelDialogue).where(PanelDialogue.character_id == char.id)
    )
    for dlg in dlg_res.all():
        dlg.character_id = None
        session.add(dlg)

    await session.flush()
    await _delete_assets(session, storage, asset_ids)
    await session.delete(char)
    if commit:
        await session.commit()
    else:
        await session.flush()

