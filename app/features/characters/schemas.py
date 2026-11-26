"""Pydantic schemas for the Characters API."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.core.models.enums import CharacterRole, CharacterStatus


class CharacterCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    role: CharacterRole = CharacterRole.SUPPORTING
    age: int | None = None
    short_description: str | None = None
    backstory: str | None = None
    personality: dict | None = None
    appearance: dict | None = None


class CharacterUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=150)
    role: CharacterRole | None = None
    age: int | None = None
    short_description: str | None = None
    backstory: str | None = None
    personality: dict | None = None
    appearance: dict | None = None
    continuity_rules: dict | None = None
    voice: dict | None = None
    sort_order: int | None = None


class CharacterRead(BaseModel):
    id: uuid.UUID
    story_id: uuid.UUID
    name: str
    role: CharacterRole
    status: CharacterStatus
    age: int | None = None
    short_description: str | None = None
    backstory: str | None = None
    personality: dict
    appearance: dict
    continuity_rules: dict
    voice: dict
    sort_order: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CharacterBrief(BaseModel):
    id: uuid.UUID
    name: str
    role: CharacterRole
    status: CharacterStatus
    short_description: str | None = None
    sort_order: int
    created_at: datetime

    model_config = {"from_attributes": True}
