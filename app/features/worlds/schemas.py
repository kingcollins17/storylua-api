"""Pydantic schemas for Worldbuilding API."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# World
# ---------------------------------------------------------------------------
class WorldRead(BaseModel):
    id: uuid.UUID
    story_id: uuid.UUID
    name: str | None = None
    description: str | None = None
    world_type: str | None = None
    rules: dict
    history: dict
    culture: dict
    technology: dict
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WorldUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    world_type: str | None = None
    rules: dict | None = None
    history: dict | None = None
    culture: dict | None = None
    technology: dict | None = None


# ---------------------------------------------------------------------------
# Locations
# ---------------------------------------------------------------------------
class LocationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    location_type: str | None = None
    visual_description: dict | None = None
    continuity_notes: str | None = None


class LocationUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=255)
    description: str | None = None
    location_type: str | None = None
    visual_description: dict | None = None
    continuity_notes: str | None = None


class LocationRead(BaseModel):
    id: uuid.UUID
    world_id: uuid.UUID
    name: str
    description: str | None = None
    location_type: str | None = None
    visual_description: dict
    continuity_notes: str | None = None
    reference_asset_id: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Lore
# ---------------------------------------------------------------------------
class LoreCreate(BaseModel):
    category: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=255)
    content: dict


class LoreUpdate(BaseModel):
    category: str | None = None
    title: str | None = None
    content: dict | None = None
    is_canonical: bool | None = None


class LoreRead(BaseModel):
    id: uuid.UUID
    world_id: uuid.UUID
    category: str
    title: str
    content: dict
    is_canonical: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

