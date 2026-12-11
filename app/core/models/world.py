"""Database models for worldbuilding: worlds, locations, lore."""

from __future__ import annotations

import uuid

from sqlalchemy import Column
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field

from app.core.models.base import BaseModel


class World(BaseModel, table=True):
    """The setting / world of a story (one-to-one with story)."""

    __tablename__ = "worlds"

    story_id: uuid.UUID = Field(foreign_key="stories.id", unique=True)
    name: str | None = None
    description: str | None = None
    world_type: str | None = None
    rules: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )
    history: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )
    culture: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )
    technology: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )
    compressed_summary: str | None = None


class WorldLocation(BaseModel, table=True):
    """A named location within the story's world."""

    __tablename__ = "world_locations"

    world_id: uuid.UUID = Field(foreign_key="worlds.id", index=True)
    name: str
    description: str | None = None
    location_type: str | None = None
    visual_description: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )
    continuity_notes: str | None = None
    reference_asset_id: uuid.UUID | None = Field(
        default=None, foreign_key="assets.id"
    )
    compressed_summary: str | None = None


class WorldLore(BaseModel, table=True):
    """An item of lore / canon for the story world."""

    __tablename__ = "world_lore"

    world_id: uuid.UUID = Field(foreign_key="worlds.id", index=True)
    category: str
    title: str
    content: dict = Field(
        sa_column=Column(JSONB, nullable=False),
    )
    is_canonical: bool = Field(default=True)
    compressed_summary: str | None = None

