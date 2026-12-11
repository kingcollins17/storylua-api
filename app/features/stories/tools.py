"""LangChain tools allowing the AI assistant to update a story and its sub-parts in the DB."""

from __future__ import annotations

import asyncio
import json
from typing import Any
from uuid import UUID

from langchain_core.tools import BaseTool, tool
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.models.asset import AIJob
from app.core.models.character import Character
from app.core.models.discovery import StoryConcept
from app.core.models.enums import CharacterRole, CreationStage, JobStatus, JobType, StoryStatus
from app.core.models.narrative import Chapter, Scene, StoryArc
from app.core.models.production import ComicPage, ComicPanel, PanelDialogue
from app.core.models.story import Story
from app.core.models.world import World, WorldLocation, WorldLore
from app.features.stories.service import run_character_reference_job, run_comic_page_image_job

_background_tasks: set[asyncio.Task[None]] = set()

_CHARACTER_ROLE_ALIASES: dict[str, CharacterRole] = {
    "protagonist": CharacterRole.PROTAGONIST,
    "main": CharacterRole.PROTAGONIST,
    "main character": CharacterRole.PROTAGONIST,
    "main_character": CharacterRole.PROTAGONIST,
    "lead": CharacterRole.PROTAGONIST,
    "hero": CharacterRole.PROTAGONIST,
    "heroine": CharacterRole.PROTAGONIST,
    "antagonist": CharacterRole.ANTAGONIST,
    "villain": CharacterRole.ANTAGONIST,
    "enemy": CharacterRole.ANTAGONIST,
    "supporting": CharacterRole.SUPPORTING,
    "side": CharacterRole.SUPPORTING,
    "ally": CharacterRole.SUPPORTING,
    "background": CharacterRole.BACKGROUND,
    "minor": CharacterRole.BACKGROUND,
    "extra": CharacterRole.BACKGROUND,
}


def _coerce_character_role(role: str) -> CharacterRole:
    """Normalize common role descriptions/aliases into a valid CharacterRole."""
    normalized = role.strip().lower().replace("-", " ")
    if normalized in _CHARACTER_ROLE_ALIASES:
        return _CHARACTER_ROLE_ALIASES[normalized]
    try:
        return CharacterRole(normalized)
    except ValueError:
        return CharacterRole.SUPPORTING


def build_story_tools(session: AsyncSession, story: Story) -> list[BaseTool]:
    """Build LangChain tools bound to a specific Story and AsyncSession."""

    async def _get_or_create_world() -> World:
        res = await session.exec(select(World).where(World.story_id == story.id))
        world = res.first()
        if world is None:
            world = World(story_id=story.id)
            session.add(world)
            await session.flush()
        return world

    @tool
    async def update_story_details(
        title: str | None = None,
        logline: str | None = None,
        synopsis: str | None = None,
        genre: list[str] | None = None,
        tone: list[str] | None = None,
        themes: list[str] | None = None,
        art_style: str | None = None,
        target_audience: str | None = None,
        current_stage: str | None = None,
        status: str | None = None,
    ) -> str:
        """Update core metadata of the story (title, logline, synopsis, genre, tone, themes, art_style, target_audience, current_stage, status)."""
        updates: dict[str, Any] = {
            "title": title,
            "logline": logline,
            "synopsis": synopsis,
            "genre": genre,
            "tone": tone,
            "themes": themes,
            "art_style": art_style,
            "target_audience": target_audience,
        }
        for key, value in updates.items():
            if value is not None:
                setattr(story, key, value)
        if current_stage is not None:
            try:
                story.current_stage = CreationStage(current_stage.strip().lower())
            except ValueError:
                pass
        if status is not None:
            try:
                story.status = StoryStatus(status.strip().lower())
            except ValueError:
                pass
        session.add(story)
        await session.flush()
        return json.dumps({"updated": "story", "story_id": str(story.id), "title": story.title})

    @tool
    async def upsert_story_concept(
        premise: str,
        logline: str | None = None,
        synopsis: str | None = None,
        genre: list[str] | None = None,
        tone: list[str] | None = None,
        themes: list[str] | None = None,
        target_audience: str | None = None,
    ) -> str:
        """Create or update the current story concept."""
        res = await session.exec(
            select(StoryConcept)
            .where(StoryConcept.story_id == story.id, StoryConcept.is_current.is_(True))  # type: ignore[union-attr]
            .order_by(StoryConcept.version.desc())  # type: ignore[union-attr]
            .limit(1)
        )
        concept = res.first()
        if concept is None:
            concept = StoryConcept(
                story_id=story.id,
                premise=premise,
                logline=logline,
                synopsis=synopsis,
                genre=genre or [],
                tone=tone or [],
                themes=themes or [],
                target_audience=target_audience,
            )
        else:
            concept.premise = premise
            if logline is not None:
                concept.logline = logline
            if synopsis is not None:
                concept.synopsis = synopsis
            if genre is not None:
                concept.genre = genre
            if tone is not None:
                concept.tone = tone
            if themes is not None:
                concept.themes = themes
            if target_audience is not None:
                concept.target_audience = target_audience
        session.add(concept)
        await session.flush()
        return json.dumps({"updated": "concept", "concept_id": str(concept.id)})

    @tool
    async def upsert_character(
        name: str,
        role: str = "supporting",
        age: int | None = None,
        short_description: str | None = None,
        backstory: str | None = None,
        personality: dict[str, Any] | None = None,
        appearance: dict[str, Any] | None = None,
        character_id: str | None = None,
    ) -> str:
        """Create a new character or update an existing character by character_id or name.

        role must be one of: 'protagonist', 'antagonist', 'supporting', 'background'.
        """
        resolved_role = _coerce_character_role(role)
        char: Character | None = None
        if character_id:
            char = await session.get(Character, UUID(character_id))
            if char is not None and char.story_id != story.id:
                char = None
        if char is None:
            res = await session.exec(
                select(Character).where(
                    Character.story_id == story.id,
                    Character.name == name,
                )
            )
            char = res.first()

        if char is None:
            char = Character(
                story_id=story.id,
                name=name,
                role=resolved_role,
                age=age,
                short_description=short_description,
                backstory=backstory,
                personality=personality or {},
                appearance=appearance or {},
            )
        else:
            char.name = name
            if role:
                char.role = resolved_role
            if age is not None:
                char.age = age
            if short_description is not None:
                char.short_description = short_description
            if backstory is not None:
                char.backstory = backstory
            if personality is not None:
                char.personality = personality
            if appearance is not None:
                char.appearance = appearance
        session.add(char)
        await session.flush()
        return json.dumps({"updated": "character", "character_id": str(char.id), "name": char.name})

    @tool
    async def delete_character(name: str | None = None, character_id: str | None = None) -> str:
        """Delete a character from the story by character_id or name."""
        char: Character | None = None
        if character_id:
            char = await session.get(Character, UUID(character_id))
            if char is not None and char.story_id != story.id:
                char = None
        elif name:
            res = await session.exec(
                select(Character).where(Character.story_id == story.id, Character.name == name)
            )
            char = res.first()
        if char is None:
            return json.dumps({"deleted": False, "reason": "Character not found"})
        await session.delete(char)
        await session.flush()
        return json.dumps({"deleted": True, "name": char.name})

    @tool
    async def update_world(
        name: str | None = None,
        description: str | None = None,
        world_type: str | None = None,
        rules: dict[str, Any] | None = None,
        history: dict[str, Any] | None = None,
        culture: dict[str, Any] | None = None,
        technology: dict[str, Any] | None = None,
    ) -> str:
        """Create or update the story's worldbuilding setting."""
        world = await _get_or_create_world()
        if name is not None:
            world.name = name
        if description is not None:
            world.description = description
        if world_type is not None:
            world.world_type = world_type
        if rules is not None:
            world.rules = rules
        if history is not None:
            world.history = history
        if culture is not None:
            world.culture = culture
        if technology is not None:
            world.technology = technology
        session.add(world)
        await session.flush()
        return json.dumps({"updated": "world", "world_id": str(world.id), "name": world.name})

    @tool
    async def upsert_world_location(
        name: str,
        description: str | None = None,
        location_type: str | None = None,
        continuity_notes: str | None = None,
    ) -> str:
        """Create or update a named location in the story's world."""
        world = await _get_or_create_world()
        res = await session.exec(
            select(WorldLocation).where(
                WorldLocation.world_id == world.id,
                WorldLocation.name == name,
            )
        )
        loc = res.first()
        if loc is None:
            loc = WorldLocation(
                world_id=world.id,
                name=name,
                description=description,
                location_type=location_type,
                continuity_notes=continuity_notes,
            )
        else:
            if description is not None:
                loc.description = description
            if location_type is not None:
                loc.location_type = location_type
            if continuity_notes is not None:
                loc.continuity_notes = continuity_notes
        session.add(loc)
        await session.flush()
        return json.dumps({"updated": "location", "location_id": str(loc.id), "name": loc.name})

    @tool
    async def upsert_world_lore(
        category: str,
        title: str,
        content: dict[str, Any],
    ) -> str:
        """Create or update a lore entry in the story's world."""
        world = await _get_or_create_world()
        res = await session.exec(
            select(WorldLore).where(
                WorldLore.world_id == world.id,
                WorldLore.title == title,
            )
        )
        lore = res.first()
        if lore is None:
            lore = WorldLore(
                world_id=world.id,
                category=category,
                title=title,
                content=content,
            )
        else:
            lore.category = category
            lore.content = content
        session.add(lore)
        await session.flush()
        return json.dumps({"updated": "lore", "lore_id": str(lore.id), "title": lore.title})

    @tool
    async def upsert_story_arc(
        title: str,
        arc_type: str = "main",
        description: str | None = None,
        beginning: dict[str, Any] | None = None,
        middle: dict[str, Any] | None = None,
        ending: dict[str, Any] | None = None,
    ) -> str:
        """Create or update a narrative arc in the story outline."""
        res = await session.exec(
            select(StoryArc).where(StoryArc.story_id == story.id, StoryArc.title == title)
        )
        arc = res.first()
        if arc is None:
            arc = StoryArc(
                story_id=story.id,
                title=title,
                arc_type=arc_type,
                description=description,
                beginning=beginning or {},
                middle=middle or {},
                ending=ending or {},
            )
        else:
            arc.arc_type = arc_type
            if description is not None:
                arc.description = description
            if beginning is not None:
                arc.beginning = beginning
            if middle is not None:
                arc.middle = middle
            if ending is not None:
                arc.ending = ending
        session.add(arc)
        await session.flush()
        return json.dumps({"updated": "arc", "arc_id": str(arc.id), "title": arc.title})

    @tool
    async def upsert_chapter(
        chapter_number: int,
        title: str,
        synopsis: str | None = None,
        opening_hook: str | None = None,
        closing_hook: str | None = None,
    ) -> str:
        """Create or update a chapter by chapter_number."""
        res = await session.exec(
            select(Chapter).where(
                Chapter.story_id == story.id,
                Chapter.chapter_number == chapter_number,
            )
        )
        ch = res.first()
        if ch is None:
            ch = Chapter(
                story_id=story.id,
                chapter_number=chapter_number,
                title=title,
                synopsis=synopsis,
                opening_hook=opening_hook,
                closing_hook=closing_hook,
            )
        else:
            ch.title = title
            if synopsis is not None:
                ch.synopsis = synopsis
            if opening_hook is not None:
                ch.opening_hook = opening_hook
            if closing_hook is not None:
                ch.closing_hook = closing_hook
        session.add(ch)
        await session.flush()
        return json.dumps({"updated": "chapter", "chapter_id": str(ch.id), "chapter_number": ch.chapter_number})

    @tool
    async def upsert_scene(
        chapter_number: int,
        scene_number: int,
        title: str,
        synopsis: str | None = None,
        emotional_tone: str | None = None,
        continuity_notes: str | None = None,
        content: dict[str, Any] | None = None,
    ) -> str:
        """Create or update a scene within a chapter (identified by chapter_number and scene_number)."""
        ch_res = await session.exec(
            select(Chapter).where(
                Chapter.story_id == story.id,
                Chapter.chapter_number == chapter_number,
            )
        )
        ch = ch_res.first()
        if ch is None:
            ch = Chapter(
                story_id=story.id,
                chapter_number=chapter_number,
                title=f"Chapter {chapter_number}",
            )
            session.add(ch)
            await session.flush()

        sc_res = await session.exec(
            select(Scene).where(
                Scene.chapter_id == ch.id,
                Scene.scene_number == scene_number,
            )
        )
        sc = sc_res.first()
        if sc is None:
            sc = Scene(
                chapter_id=ch.id,
                scene_number=scene_number,
                title=title,
                synopsis=synopsis,
                emotional_tone=emotional_tone,
                continuity_notes=continuity_notes,
                content=content or {},
            )
        else:
            sc.title = title
            if synopsis is not None:
                sc.synopsis = synopsis
            if emotional_tone is not None:
                sc.emotional_tone = emotional_tone
            if continuity_notes is not None:
                sc.continuity_notes = continuity_notes
            if content is not None:
                sc.content = content
        session.add(sc)
        await session.flush()
        return json.dumps({"updated": "scene", "scene_id": str(sc.id), "scene_number": sc.scene_number})

    @tool
    async def upsert_page_panel(
        chapter_number: int,
        scene_number: int,
        panel_number: int,
        description: str,
        camera_angle: str | None = None,
        camera_distance: str | None = None,
        characters_present: list[str] | None = None,
        actions: list[str] | None = None,
        expressions: dict[str, Any] | None = None,
        continuity_notes: str | None = None,
        page_layout: dict[str, Any] | None = None,
    ) -> str:
        """Create or update a panel description on the ComicPage mapped 1-to-1 to a scene."""
        ch_res = await session.exec(
            select(Chapter).where(
                Chapter.story_id == story.id,
                Chapter.chapter_number == chapter_number,
            )
        )
        ch = ch_res.first()
        if ch is None:
            ch = Chapter(
                story_id=story.id,
                chapter_number=chapter_number,
                title=f"Chapter {chapter_number}",
            )
            session.add(ch)
            await session.flush()

        sc_res = await session.exec(
            select(Scene).where(
                Scene.chapter_id == ch.id,
                Scene.scene_number == scene_number,
            )
        )
        sc = sc_res.first()
        if sc is None:
            sc = Scene(
                chapter_id=ch.id,
                scene_number=scene_number,
                title=f"Scene {scene_number}",
            )
            session.add(sc)
            await session.flush()

        page_res = await session.exec(select(ComicPage).where(ComicPage.scene_id == sc.id))
        page = page_res.first()
        if page is None:
            page = ComicPage(
                scene_id=sc.id,
                chapter_id=ch.id,
                page_number=scene_number,
                page_layout=page_layout or {},
            )
            session.add(page)
            await session.flush()
        elif page_layout is not None:
            page.page_layout = page_layout
            session.add(page)
            await session.flush()

        panel_res = await session.exec(
            select(ComicPanel).where(
                ComicPanel.page_id == page.id,
                ComicPanel.panel_number == panel_number,
            )
        )
        panel = panel_res.first()
        if panel is None:
            panel = ComicPanel(
                page_id=page.id,
                panel_number=panel_number,
                description=description,
                camera_angle=camera_angle,
                camera_distance=camera_distance,
                characters_present=characters_present or [],
                actions=actions or [],
                expressions=expressions or {},
                continuity_notes=continuity_notes,
            )
        else:
            panel.description = description
            if camera_angle is not None:
                panel.camera_angle = camera_angle
            if camera_distance is not None:
                panel.camera_distance = camera_distance
            if characters_present is not None:
                panel.characters_present = characters_present
            if actions is not None:
                panel.actions = actions
            if expressions is not None:
                panel.expressions = expressions
            if continuity_notes is not None:
                panel.continuity_notes = continuity_notes
        session.add(panel)
        await session.flush()
        return json.dumps(
            {
                "updated": "page_panel",
                "page_id": str(page.id),
                "panel_id": str(panel.id),
                "panel_number": panel.panel_number,
            }
        )

    @tool
    async def generate_character_reference(
        character_name: str,
        view_type: str = "portrait",
        prompt_override: str | None = None,
    ) -> str:
        """Queue background generation of a character's reference image and link it in the DB."""
        res = await session.exec(
            select(Character).where(
                Character.story_id == story.id,
                Character.name == character_name,
            )
        )
        char = res.first()
        if char is None:
            return json.dumps({"queued": False, "reason": f"Character '{character_name}' not found"})

        job = AIJob(
            user_id=story.owner_id,
            story_id=story.id,
            job_type=JobType.CHARACTER_IMAGE,
            status=JobStatus.QUEUED,
            input_payload={
                "character_id": str(char.id),
                "character_name": char.name,
                "view_type": view_type,
            },
        )
        session.add(job)
        await session.flush()

        task = asyncio.create_task(
            run_character_reference_job(
                job_id=job.id,
                story_id=story.id,
                character_id=char.id,
                prompt_override=prompt_override,
                view_type=view_type,
            )
        )
        _background_tasks.add(task)
        task.add_done_callback(_background_tasks.discard)

        return json.dumps(
            {
                "queued": True,
                "job_id": str(job.id),
                "job_type": job.job_type.value,
                "character_id": str(char.id),
                "character_name": char.name,
            }
        )

    @tool
    async def save_comic_page(
        chapter_number: int,
        scene_number: int,
        panels: list[dict[str, Any]],
        page_layout: dict[str, Any] | None = None,
    ) -> str:
        """Batch create or update a ComicPage (mapped 1-to-1 to a scene) with all its panels and optional dialogue.

        Each item in panels should be a dict with:
        - panel_number (int, required)
        - description (str, required)
        - camera_angle (str, optional)
        - camera_distance (str, optional)
        - characters_present (list[str], optional)
        - actions (list[str], optional)
        - expressions (dict, optional)
        - continuity_notes (str, optional)
        - dialogue (list[dict] with 'text', optional 'dialogue_type' and 'bubble_style', optional)
        """
        ch_res = await session.exec(
            select(Chapter).where(
                Chapter.story_id == story.id,
                Chapter.chapter_number == chapter_number,
            )
        )
        ch = ch_res.first()
        if ch is None:
            ch = Chapter(
                story_id=story.id,
                chapter_number=chapter_number,
                title=f"Chapter {chapter_number}",
            )
            session.add(ch)
            await session.flush()

        sc_res = await session.exec(
            select(Scene).where(
                Scene.chapter_id == ch.id,
                Scene.scene_number == scene_number,
            )
        )
        sc = sc_res.first()
        if sc is None:
            sc = Scene(
                chapter_id=ch.id,
                scene_number=scene_number,
                title=f"Scene {scene_number}",
            )
            session.add(sc)
            await session.flush()

        page_res = await session.exec(select(ComicPage).where(ComicPage.scene_id == sc.id))
        page = page_res.first()
        if page is None:
            page = ComicPage(
                scene_id=sc.id,
                chapter_id=ch.id,
                page_number=scene_number,
                page_layout=page_layout or {},
            )
            session.add(page)
            await session.flush()
        elif page_layout is not None:
            page.page_layout = page_layout
            session.add(page)
            await session.flush()

        saved_panels = 0
        for p_data in panels:
            p_num = int(p_data["panel_number"])
            p_desc = str(p_data["description"])
            panel_res = await session.exec(
                select(ComicPanel).where(
                    ComicPanel.page_id == page.id,
                    ComicPanel.panel_number == p_num,
                )
            )
            panel = panel_res.first()
            if panel is None:
                panel = ComicPanel(
                    page_id=page.id,
                    panel_number=p_num,
                    description=p_desc,
                    camera_angle=p_data.get("camera_angle"),
                    camera_distance=p_data.get("camera_distance"),
                    characters_present=p_data.get("characters_present") or [],
                    actions=p_data.get("actions") or [],
                    expressions=p_data.get("expressions") or {},
                    continuity_notes=p_data.get("continuity_notes"),
                )
            else:
                panel.description = p_desc
                if "camera_angle" in p_data:
                    panel.camera_angle = p_data["camera_angle"]
                if "camera_distance" in p_data:
                    panel.camera_distance = p_data["camera_distance"]
                if "characters_present" in p_data:
                    panel.characters_present = p_data["characters_present"] or []
                if "actions" in p_data:
                    panel.actions = p_data["actions"] or []
                if "expressions" in p_data:
                    panel.expressions = p_data["expressions"] or {}
                if "continuity_notes" in p_data:
                    panel.continuity_notes = p_data["continuity_notes"]
            session.add(panel)
            await session.flush()
            saved_panels += 1

            dialogue_items = p_data.get("dialogue") or []
            if dialogue_items:
                existing_dlg = await session.exec(
                    select(PanelDialogue).where(PanelDialogue.panel_id == panel.id)
                )
                for old_d in existing_dlg.all():
                    await session.delete(old_d)
                await session.flush()
                for idx, d_item in enumerate(dialogue_items, start=1):
                    dlg = PanelDialogue(
                        panel_id=panel.id,
                        dialogue_type=str(d_item.get("dialogue_type", "speech")),
                        text=str(d_item["text"]),
                        sequence_number=int(d_item.get("sequence_number", idx)),
                        bubble_style=str(d_item.get("bubble_style", "normal")),
                    )
                    session.add(dlg)
                await session.flush()

        return json.dumps(
            {
                "updated": "comic_page",
                "page_id": str(page.id),
                "page_number": page.page_number,
                "panels_saved": saved_panels,
            }
        )

    @tool
    async def delete_page_panel(
        chapter_number: int,
        scene_number: int,
        panel_number: int,
    ) -> str:
        """Delete a panel (and its dialogue) from a scene's comic page."""
        ch_res = await session.exec(
            select(Chapter).where(
                Chapter.story_id == story.id,
                Chapter.chapter_number == chapter_number,
            )
        )
        ch = ch_res.first()
        if ch is None:
            return json.dumps({"deleted": False, "reason": "Chapter not found"})
        sc_res = await session.exec(
            select(Scene).where(
                Scene.chapter_id == ch.id,
                Scene.scene_number == scene_number,
            )
        )
        sc = sc_res.first()
        if sc is None:
            return json.dumps({"deleted": False, "reason": "Scene not found"})
        page_res = await session.exec(select(ComicPage).where(ComicPage.scene_id == sc.id))
        page = page_res.first()
        if page is None:
            return json.dumps({"deleted": False, "reason": "ComicPage not found"})
        panel_res = await session.exec(
            select(ComicPanel).where(
                ComicPanel.page_id == page.id,
                ComicPanel.panel_number == panel_number,
            )
        )
        panel = panel_res.first()
        if panel is None:
            return json.dumps({"deleted": False, "reason": "Panel not found"})

        dlg_res = await session.exec(select(PanelDialogue).where(PanelDialogue.panel_id == panel.id))
        for d in dlg_res.all():
            await session.delete(d)
        await session.delete(panel)
        await session.flush()
        return json.dumps({"deleted": True, "panel_number": panel_number})

    @tool
    async def generate_comic_page_image(
        chapter_number: int,
        scene_number: int,
        prompt_override: str | None = None,
    ) -> str:
        """Queue background generation of the single image for a scene's ComicPage (including all its panels)."""
        ch_res = await session.exec(
            select(Chapter).where(
                Chapter.story_id == story.id,
                Chapter.chapter_number == chapter_number,
            )
        )
        ch = ch_res.first()
        if ch is None:
            return json.dumps({"queued": False, "reason": f"Chapter {chapter_number} not found"})
        sc_res = await session.exec(
            select(Scene).where(
                Scene.chapter_id == ch.id,
                Scene.scene_number == scene_number,
            )
        )
        sc = sc_res.first()
        if sc is None:
            return json.dumps({"queued": False, "reason": f"Scene {scene_number} not found"})
        page_res = await session.exec(select(ComicPage).where(ComicPage.scene_id == sc.id))
        page = page_res.first()
        if page is None:
            return json.dumps({"queued": False, "reason": "No ComicPage found for this scene"})

        job = AIJob(
            user_id=story.owner_id,
            story_id=story.id,
            job_type=JobType.COMIC_RENDER,
            status=JobStatus.QUEUED,
            input_payload={
                "page_id": str(page.id),
                "scene_id": str(sc.id),
                "chapter_number": chapter_number,
                "scene_number": scene_number,
            },
        )
        session.add(job)
        await session.flush()

        task = asyncio.create_task(
            run_comic_page_image_job(
                job_id=job.id,
                story_id=story.id,
                page_id=page.id,
                prompt_override=prompt_override,
            )
        )
        _background_tasks.add(task)
        task.add_done_callback(_background_tasks.discard)

        return json.dumps(
            {
                "queued": True,
                "job_id": str(job.id),
                "job_type": job.job_type.value,
                "page_id": str(page.id),
                "page_number": page.page_number,
            }
        )

    return [
        update_story_details,
        upsert_story_concept,
        upsert_character,
        delete_character,
        update_world,
        upsert_world_location,
        upsert_world_lore,
        upsert_story_arc,
        upsert_chapter,
        upsert_scene,
        upsert_page_panel,
        save_comic_page,
        delete_page_panel,
        generate_character_reference,
        generate_comic_page_image,
    ]

