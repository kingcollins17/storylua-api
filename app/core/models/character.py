"""Database models for characters, references, and relationships."""

from __future__ import annotations

import uuid

from sqlalchemy import Column, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field

from app.core.models.base import BaseModel
from app.core.models.enums import ApprovalStatus, CharacterRole, CharacterStatus


class Character(BaseModel, table=True):
    """A character within a story project."""

    __tablename__ = "characters"
    __table_args__ = (
        Index("ix_characters_story_status", "story_id", "status"),
    )

    story_id: uuid.UUID = Field(foreign_key="stories.id", index=True)
    name: str = Field(max_length=150)
    role: CharacterRole = Field(default=CharacterRole.SUPPORTING)
    status: CharacterStatus = Field(default=CharacterStatus.DRAFT, index=True)

    age: int | None = None
    short_description: str | None = None
    backstory: str | None = None

    personality: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )
    appearance: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )
    continuity_rules: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )
    voice: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )

    sort_order: int = Field(default=0)
    compressed_summary: str | None = None


class CharacterReference(BaseModel, table=True):
    """An approved visual reference image for a character."""

    __tablename__ = "character_references"
    __table_args__ = (
        Index("ix_charref_canonical", "character_id", "is_canonical"),
    )

    character_id: uuid.UUID = Field(foreign_key="characters.id", index=True)
    asset_id: uuid.UUID = Field(foreign_key="assets.id", index=True)
    reference_type: str = Field(default="canonical")
    view_type: str = Field(default="portrait")
    is_canonical: bool = Field(default=False)
    approval_status: ApprovalStatus = Field(default=ApprovalStatus.PENDING)
    generation_metadata: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )


class CharacterRelationship(BaseModel, table=True):
    """A directional relationship between two characters."""

    __tablename__ = "character_relationships"

    story_id: uuid.UUID = Field(foreign_key="stories.id", index=True)
    character_a_id: uuid.UUID = Field(foreign_key="characters.id", index=True)
    character_b_id: uuid.UUID = Field(foreign_key="characters.id", index=True)
    relationship_type: str
    description: str | None = None
    relationship_state: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )
    compressed_summary: str | None = None

