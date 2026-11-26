"""Pydantic schemas for arcs, chapters, and scenes."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.core.models.enums import ApprovalStatus, ChapterStatus, SceneStatus


class ArcCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    arc_type: str = "main"
    description: str | None = None
    beginning: dict | None = None
    middle: dict | None = None
    ending: dict | None = None


class ArcUpdate(BaseModel):
    title: str | None = None
    arc_type: str | None = None
    description: str | None = None
    beginning: dict | None = None
    middle: dict | None = None
    ending: dict | None = None
    sort_order: int | None = None


class ArcRead(BaseModel):
    id: uuid.UUID
    story_id: uuid.UUID
    title: str
    arc_type: str
    description: str | None = None
    beginning: dict
    middle: dict
    ending: dict
    status: ApprovalStatus
    sort_order: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ChapterCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    chapter_number: int = Field(ge=1)
    arc_id: uuid.UUID | None = None
    synopsis: str | None = None
    opening_hook: str | None = None
    closing_hook: str | None = None


class ChapterUpdate(BaseModel):
    title: str | None = None
    synopsis: str | None = None
    opening_hook: str | None = None
    closing_hook: str | None = None
    metadata_json: dict | None = None


class ChapterRead(BaseModel):
    id: uuid.UUID
    story_id: uuid.UUID
    arc_id: uuid.UUID | None = None
    title: str
    chapter_number: int
    synopsis: str | None = None
    opening_hook: str | None = None
    closing_hook: str | None = None
    status: ChapterStatus
    approval_status: ApprovalStatus
    metadata_json: dict
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SceneCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    scene_number: int = Field(ge=1)
    synopsis: str | None = None
    location_id: uuid.UUID | None = None
    content: dict | None = None
    emotional_tone: str | None = None
    continuity_notes: str | None = None


class SceneUpdate(BaseModel):
    title: str | None = None
    synopsis: str | None = None
    location_id: uuid.UUID | None = None
    content: dict | None = None
    emotional_tone: str | None = None
    continuity_notes: str | None = None


class SceneRead(BaseModel):
    id: uuid.UUID
    chapter_id: uuid.UUID
    title: str
    scene_number: int
    synopsis: str | None = None
    location_id: uuid.UUID | None = None
    status: SceneStatus
    approval_status: ApprovalStatus
    content: dict
    emotional_tone: str | None = None
    continuity_notes: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
