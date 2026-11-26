"""Pydantic schemas for the Stories API."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.core.models.enums import (
    CreationMode,
    CreationStage,
    StoryStatus,
    Visibility,
)


class StoryCreate(BaseModel):
    """Payload for creating a new story project."""

    title: str = Field(default="Untitled Story", max_length=255)
    initial_idea: str = Field(min_length=1, max_length=5000)
    creation_mode: CreationMode = CreationMode.GUIDED


class StoryUpdate(BaseModel):
    """Partial-update payload for a story."""

    title: str | None = Field(default=None, max_length=255)
    logline: str | None = None
    synopsis: str | None = None
    genre: list[str] | None = None
    tone: list[str] | None = None
    themes: list[str] | None = None
    art_style: str | None = None
    target_audience: str | None = None
    visibility: Visibility | None = None
    story_settings: dict | None = None


class StoryRead(BaseModel):
    """Full story representation for API responses."""

    id: uuid.UUID
    owner_id: uuid.UUID
    title: str
    initial_idea: str
    logline: str | None = None
    synopsis: str | None = None
    genre: list[str]
    tone: list[str]
    themes: list[str]
    status: StoryStatus
    current_stage: CreationStage
    creation_mode: CreationMode
    visibility: Visibility
    art_style: str | None = None
    target_audience: str | None = None
    story_settings: dict
    cover_asset_id: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class StoryBrief(BaseModel):
    """Lightweight story representation for list endpoints."""

    id: uuid.UUID
    title: str
    initial_idea: str
    status: StoryStatus
    current_stage: CreationStage
    art_style: str | None = None
    cover_asset_id: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
