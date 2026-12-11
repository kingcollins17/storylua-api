"""Database models for the Stories domain."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Column, Index, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field

from app.core.models.base import BaseModel
from app.core.models.enums import (
    CollaboratorRole,
    CreationMode,
    CreationStage,
    StoryStatus,
    Visibility,
)


class Story(BaseModel, table=True):
    """A user's comic-creation project."""

    __tablename__ = "stories"
    __table_args__ = (
        Index("ix_stories_owner_updated", "owner_id", "updated_at"),
        Index("ix_stories_status_stage", "status", "current_stage"),
    )

    owner_id: uuid.UUID = Field(foreign_key="users.id", index=True)
    title: str = Field(default="Untitled Story", max_length=255)
    initial_idea: str
    logline: str | None = None
    synopsis: str | None = None

    genre: list[str] = Field(
        default_factory=list,
        sa_column=Column(JSONB, nullable=False, server_default="[]"),
    )
    tone: list[str] = Field(
        default_factory=list,
        sa_column=Column(JSONB, nullable=False, server_default="[]"),
    )
    themes: list[str] = Field(
        default_factory=list,
        sa_column=Column(JSONB, nullable=False, server_default="[]"),
    )

    status: StoryStatus = Field(default=StoryStatus.DRAFT, index=True)
    current_stage: CreationStage = Field(default=CreationStage.DISCOVERY, index=True)
    creation_mode: CreationMode = Field(default=CreationMode.GUIDED)
    visibility: Visibility = Field(default=Visibility.PRIVATE)

    art_style: str | None = None
    target_audience: str | None = None

    story_settings: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )

    cover_asset_id: uuid.UUID | None = Field(default=None, foreign_key="assets.id")
    compressed_summary: str | None = None
    deleted_at: datetime | None = None


class StoryCollaborator(BaseModel, table=True):
    """Junction between stories and collaborating users."""

    __tablename__ = "story_collaborators"
    __table_args__ = (
        UniqueConstraint("story_id", "user_id", name="uq_story_collaborator"),
    )

    story_id: uuid.UUID = Field(foreign_key="stories.id", index=True)
    user_id: uuid.UUID = Field(foreign_key="users.id", index=True)
    role: CollaboratorRole = Field(default=CollaboratorRole.VIEWER)


class StoryVersion(BaseModel, table=True):
    """Immutable snapshot of a story at a point in time."""

    __tablename__ = "story_versions"

    story_id: uuid.UUID = Field(foreign_key="stories.id", index=True)
    version_number: int
    snapshot: dict = Field(sa_column=Column(JSONB, nullable=False))
    change_summary: str | None = None
    created_by: uuid.UUID | None = Field(default=None, foreign_key="users.id")

