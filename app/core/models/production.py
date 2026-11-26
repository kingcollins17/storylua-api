"""Database models for storyboards, comic panels, dialogue, pages, and exports."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Column, Index, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field

from app.core.models.base import BaseModel
from app.core.models.enums import (
    ApprovalStatus,
    ExportFormat,
    JobStatus,
    PanelStatus,
)


class Storyboard(BaseModel, table=True):
    """A versioned storyboard plan for a scene."""

    __tablename__ = "storyboards"
    __table_args__ = (
        Index("ix_storyboard_scene_current", "scene_id", "is_current"),
    )

    scene_id: uuid.UUID = Field(foreign_key="scenes.id", index=True)
    version: int = Field(default=1)
    title: str | None = None
    notes: str | None = None
    approval_status: ApprovalStatus = Field(default=ApprovalStatus.PENDING)
    is_current: bool = Field(default=True)
    generation_metadata: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )


class StoryboardPanel(BaseModel, table=True):
    """A single panel specification within a storyboard."""

    __tablename__ = "storyboard_panels"
    __table_args__ = (
        Index("ix_sb_panel_order", "storyboard_id", "panel_number"),
    )

    storyboard_id: uuid.UUID = Field(foreign_key="storyboards.id", index=True)
    panel_number: int
    description: str
    camera_angle: str | None = None
    camera_distance: str | None = None
    composition: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )
    characters_present: list[str] = Field(
        default_factory=list,
        sa_column=Column(JSONB, nullable=False, server_default="[]"),
    )
    actions: list[str] = Field(
        default_factory=list,
        sa_column=Column(JSONB, nullable=False, server_default="[]"),
    )
    expressions: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )
    dialogue: list[dict] = Field(
        default_factory=list,
        sa_column=Column(JSONB, nullable=False, server_default="[]"),
    )
    continuity_notes: str | None = None


class ComicPanel(BaseModel, table=True):
    """A generated comic panel tied to a scene and optionally a storyboard spec."""

    __tablename__ = "comic_panels"
    __table_args__ = (
        Index("ix_comic_panel_scene_order", "scene_id", "panel_number"),
    )

    scene_id: uuid.UUID = Field(foreign_key="scenes.id", index=True)
    storyboard_panel_id: uuid.UUID | None = Field(
        default=None, foreign_key="storyboard_panels.id", index=True
    )
    panel_number: int
    status: PanelStatus = Field(default=PanelStatus.PLANNED, index=True)
    approval_status: ApprovalStatus = Field(default=ApprovalStatus.PENDING)
    current_asset_id: uuid.UUID | None = Field(
        default=None, foreign_key="assets.id"
    )
    layout: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )
    generation_prompt: str | None = None
    revision_number: int = Field(default=1)


class PanelDialogue(BaseModel, table=True):
    """Dialogue / speech bubble attached to a comic panel."""

    __tablename__ = "panel_dialogue"
    __table_args__ = (
        UniqueConstraint("panel_id", "sequence_number", name="uq_panel_dialogue_sequence"),
    )

    panel_id: uuid.UUID = Field(foreign_key="comic_panels.id", index=True)
    character_id: uuid.UUID | None = Field(
        default=None, foreign_key="characters.id"
    )
    dialogue_type: str = Field(default="speech")
    text: str
    sequence_number: int
    bubble_style: str = Field(default="normal")
    position: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )
    style: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )


class ComicPage(BaseModel, table=True):
    """An assembled comic page rendered from one or more panels."""

    __tablename__ = "comic_pages"
    __table_args__ = (
        UniqueConstraint("chapter_id", "page_number", name="uq_chapter_page_number"),
    )

    chapter_id: uuid.UUID = Field(foreign_key="chapters.id", index=True)
    page_number: int
    page_layout: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )
    rendered_asset_id: uuid.UUID | None = Field(
        default=None, foreign_key="assets.id"
    )
    status: str = Field(default="draft")
    revision_number: int = Field(default=1)


class ComicExport(BaseModel, table=True):
    """A requested export of a story into PDF/CBZ/image formats."""

    __tablename__ = "comic_exports"
    __table_args__ = (
        Index("ix_export_story_status", "story_id", "status"),
    )

    story_id: uuid.UUID = Field(foreign_key="stories.id", index=True)
    user_id: uuid.UUID = Field(foreign_key="users.id", index=True)
    format: ExportFormat
    export_settings: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )
    status: JobStatus = Field(default=JobStatus.QUEUED, index=True)
    asset_id: uuid.UUID | None = Field(default=None, foreign_key="assets.id")
    error_message: str | None = None
    completed_at: datetime | None = None

