"""Ultra-compressed story summaries and context builder for the AI agent."""

from __future__ import annotations

from typing import Any

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.models.character import Character
from app.core.models.discovery import StoryConcept
from app.core.models.narrative import Chapter, Scene, StoryArc
from app.core.models.production import ComicPage, ComicPanel
from app.core.models.story import Story
from app.core.models.world import World, WorldLocation, WorldLore

MAX_SUMMARY_LEN = 350


def normalize_compressed_summary(text: str | None, max_len: int = MAX_SUMMARY_LEN) -> str | None:
    """Collapse whitespace into a single compact line capped at *max_len* characters."""
    if text is None:
        return None
    compact = " ".join(text.split()).strip()
    if not compact:
        return None
    if len(compact) <= max_len:
        return compact
    return compact[: max_len - 1].rstrip() + "…"


def format_compressed_summary(obj_id: Any, explicit: str | None, fallback: str) -> str:
    """Ensure the compressed summary is normalized and always includes the object's ID."""
    body = normalize_compressed_summary(explicit) or normalize_compressed_summary(fallback) or ""
    id_str = str(obj_id)
    if id_str and id_str not in body:
        body = f"id:{id_str} | {body}" if body else f"id:{id_str}"
    return normalize_compressed_summary(body) or f"id:{id_str}"


def _resolve_summary(obj_id: Any, explicit: str | None, fallback: str) -> str:
    return format_compressed_summary(obj_id, explicit, fallback)


def compress_story(story: Story) -> str:
    parts = [story.title]
    if story.genre:
        parts.append(",".join(story.genre[:3]))
    if story.art_style:
        parts.append(f"style:{story.art_style}")
    summary = story.logline or story.synopsis or story.initial_idea
    if summary:
        parts.append(summary)
    return _resolve_summary(story.id, None, " | ".join(parts))


def compress_concept(concept: StoryConcept) -> str:
    parts = [concept.premise]
    if concept.genre:
        parts.append(",".join(concept.genre[:3]))
    if concept.tone:
        parts.append(",".join(concept.tone[:2]))
    return _resolve_summary(concept.id, None, " | ".join(parts))


def compress_character(char: Character) -> str:
    role_val = getattr(char.role, "value", char.role)
    parts = [f"{char.name}({role_val})"]
    if char.short_description:
        parts.append(char.short_description)
    elif char.appearance:
        parts.append(",".join(f"{k}:{v}" for k, v in list(char.appearance.items())[:3]))
    return _resolve_summary(char.id, None, ": ".join(parts))


def compress_world(world: World) -> str:
    parts = [world.name or "World"]
    if world.world_type:
        parts.append(f"({world.world_type})")
    if world.description:
        parts.append(world.description)
    return _resolve_summary(world.id, None, " ".join(parts))


def compress_location(loc: WorldLocation) -> str:
    parts = [loc.name]
    if loc.location_type:
        parts.append(f"({loc.location_type})")
    if loc.description:
        parts.append(loc.description)
    return _resolve_summary(loc.id, None, " ".join(parts))


def compress_lore(lore: WorldLore) -> str:
    return _resolve_summary(lore.id, None, f"[{lore.category}] {lore.title}")


def compress_arc(arc: StoryArc) -> str:
    parts = [f"{arc.title}({arc.arc_type})"]
    if arc.description:
        parts.append(arc.description)
    return _resolve_summary(arc.id, None, ": ".join(parts))


def compress_chapter(chapter: Chapter) -> str:
    parts = [f"Ch{chapter.chapter_number}:{chapter.title}"]
    if chapter.synopsis:
        parts.append(chapter.synopsis)
    return _resolve_summary(chapter.id, None, " - ".join(parts))


def compress_scene(scene: Scene) -> str:
    parts = [f"Sc{scene.scene_number}:{scene.title}"]
    if scene.synopsis:
        parts.append(scene.synopsis)
    elif scene.emotional_tone:
        parts.append(f"tone:{scene.emotional_tone}")
    return _resolve_summary(scene.id, None, " - ".join(parts))


def compress_page(page: ComicPage, panel_count: int | None = None) -> str:
    bits = [f"Pg{page.page_number}", page.status]
    if panel_count is not None:
        bits.append(f"{panel_count}p")
    return _resolve_summary(page.id, None, " ".join(bits))


def compress_panel(panel: ComicPanel) -> str:
    parts = [f"P{panel.panel_number}"]
    if panel.camera_angle:
        parts.append(panel.camera_angle)
    if panel.characters_present:
        parts.append(",".join(panel.characters_present[:3]))
    if panel.description:
        parts.append(panel.description)
    return _resolve_summary(panel.id, None, ": ".join(parts))


async def build_compressed_story_context(session: AsyncSession, story: Story) -> str:
    """Build an ultra-compact context string from the compressed_summary of each story part."""
    lines: list[str] = [f"[STORY] {story.compressed_summary or compress_story(story)}"]

    concept_res = await session.exec(
        select(StoryConcept)
        .where(StoryConcept.story_id == story.id, StoryConcept.is_current.is_(True))  # type: ignore[union-attr]
        .order_by(StoryConcept.version.desc())  # type: ignore[union-attr]
        .limit(1)
    )
    concept = concept_res.first()
    if concept is not None:
        lines.append(f"[CONCEPT] {concept.compressed_summary or compress_concept(concept)}")

    chars_res = await session.exec(
        select(Character)
        .where(Character.story_id == story.id)
        .order_by(Character.sort_order, Character.created_at)
    )
    for char in chars_res.all():
        lines.append(f"[CHAR] {char.compressed_summary or compress_character(char)}")

    world_res = await session.exec(select(World).where(World.story_id == story.id))
    world = world_res.first()
    if world is not None:
        lines.append(f"[WORLD] {world.compressed_summary or compress_world(world)}")
        locs_res = await session.exec(
            select(WorldLocation)
            .where(WorldLocation.world_id == world.id)
            .order_by(WorldLocation.created_at)
        )
        for loc in locs_res.all():
            lines.append(f"  [LOC] {loc.compressed_summary or compress_location(loc)}")
        lore_res = await session.exec(
            select(WorldLore)
            .where(WorldLore.world_id == world.id)
            .order_by(WorldLore.created_at)
        )
        for lore in lore_res.all():
            lines.append(f"  [LORE] {lore.compressed_summary or compress_lore(lore)}")

    arcs_res = await session.exec(
        select(StoryArc)
        .where(StoryArc.story_id == story.id)
        .order_by(StoryArc.sort_order, StoryArc.created_at)
    )
    for arc in arcs_res.all():
        lines.append(f"[ARC] {arc.compressed_summary or compress_arc(arc)}")

    chapters_res = await session.exec(
        select(Chapter)
        .where(Chapter.story_id == story.id)
        .order_by(Chapter.chapter_number)
    )
    for ch in chapters_res.all():
        lines.append(f"[CH {ch.chapter_number}] {ch.compressed_summary or compress_chapter(ch)}")
        scenes_res = await session.exec(
            select(Scene)
            .where(Scene.chapter_id == ch.id)
            .order_by(Scene.scene_number)
        )
        for sc in scenes_res.all():
            lines.append(
                f"  [SC {ch.chapter_number}.{sc.scene_number}] "
                f"{sc.compressed_summary or compress_scene(sc)}"
            )
            page_res = await session.exec(select(ComicPage).where(ComicPage.scene_id == sc.id))
            page = page_res.first()
            if page is not None:
                panels_res = await session.exec(
                    select(ComicPanel)
                    .where(ComicPanel.page_id == page.id)
                    .order_by(ComicPanel.panel_number)
                )
                panels = list(panels_res.all())
                lines.append(
                    f"    [PAGE {page.page_number}] "
                    f"{page.compressed_summary or compress_page(page, len(panels))}"
                )
                for panel in panels:
                    lines.append(
                        f"      [P{panel.panel_number}] "
                        f"{panel.compressed_summary or compress_panel(panel)}"
                    )

    return "\n".join(lines)

