"""Database models for story arcs, chapters, and scenes."""

from __future__ import annotations

import uuid

from sqlalchemy import Column, Index, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field

from app.core.models.base import BaseModel
from app.core.models.enums import ApprovalStatus, ChapterStatus, SceneStatus


class StoryArc(BaseModel, table=True):
    """A narrative arc (main, character, subplot, etc.)."""

    __tablename__ = "story_arcs"
    __table_args__ = (
        Index("ix_arcs_story_order", "story_id", "sort_order"),
    )

    story_id: uuid.UUID = Field(foreign_key="stories.id", index=True)
    title: str
    arc_type: str = Field(default="main")
    description: str | None = None

    beginning: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )
    middle: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )
    ending: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )

    status: ApprovalStatus = Field(default=ApprovalStatus.PENDING)
    sort_order: int = Field(default=0)
    compressed_summary: str | None = None


class Chapter(BaseModel, table=True):
    """A chapter belonging to a story."""

    __tablename__ = "chapters"
    __table_args__ = (
        UniqueConstraint("story_id", "chapter_number", name="uq_story_chapter_number"),
    )

    story_id: uuid.UUID = Field(foreign_key="stories.id", index=True)
    arc_id: uuid.UUID | None = Field(default=None, foreign_key="story_arcs.id")
    title: str
    chapter_number: int
    synopsis: str | None = None
    opening_hook: str | None = None
    closing_hook: str | None = None

    status: ChapterStatus = Field(default=ChapterStatus.DRAFT, index=True)
    approval_status: ApprovalStatus = Field(default=ApprovalStatus.PENDING)
    metadata_json: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )
    compressed_summary: str | None = None


class Scene(BaseModel, table=True):
    """A scene within a chapter."""

    __tablename__ = "scenes"
    __table_args__ = (
        UniqueConstraint("chapter_id", "scene_number", name="uq_chapter_scene_number"),
    )

    chapter_id: uuid.UUID = Field(foreign_key="chapters.id", index=True)
    title: str
    scene_number: int
    synopsis: str | None = None

    location_id: uuid.UUID | None = Field(
        default=None, foreign_key="world_locations.id"
    )

    status: SceneStatus = Field(default=SceneStatus.DRAFT, index=True)
    approval_status: ApprovalStatus = Field(default=ApprovalStatus.PENDING)

    content: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )
    emotional_tone: str | None = None
    continuity_notes: str | None = None
    compressed_summary: str | None = None

