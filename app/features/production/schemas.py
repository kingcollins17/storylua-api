"""Pydantic schemas for storyboards, panels, dialogue, pages, and exports."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.core.models.enums import ApprovalStatus, ExportFormat, JobStatus, PanelStatus


class StoryboardRead(BaseModel):
    id: uuid.UUID
    scene_id: uuid.UUID
    version: int
    title: str | None = None
    notes: str | None = None
    approval_status: ApprovalStatus
    is_current: bool
    generation_metadata: dict
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class StoryboardPanelCreate(BaseModel):
    panel_number: int = Field(ge=1)
    description: str
    camera_angle: str | None = None
    camera_distance: str | None = None
    composition: dict | None = None
    characters_present: list[str] | None = None
    actions: list[str] | None = None
    expressions: dict | None = None
    dialogue: list[dict] | None = None
    continuity_notes: str | None = None


class StoryboardPanelRead(BaseModel):
    id: uuid.UUID
    storyboard_id: uuid.UUID
    panel_number: int
    description: str
    camera_angle: str | None = None
    camera_distance: str | None = None
    composition: dict
    characters_present: list[str]
    actions: list[str]
    expressions: dict
    dialogue: list[dict]
    continuity_notes: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ComicPanelRead(BaseModel):
    id: uuid.UUID
    scene_id: uuid.UUID
    storyboard_panel_id: uuid.UUID | None = None
    panel_number: int
    status: PanelStatus
    approval_status: ApprovalStatus
    current_asset_id: uuid.UUID | None = None
    layout: dict
    generation_prompt: str | None = None
    revision_number: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PanelDialogueCreate(BaseModel):
    character_id: uuid.UUID | None = None
    dialogue_type: str = "speech"
    text: str
    sequence_number: int = Field(ge=1)
    bubble_style: str = "normal"
    position: dict | None = None
    style: dict | None = None


class PanelDialogueRead(BaseModel):
    id: uuid.UUID
    panel_id: uuid.UUID
    character_id: uuid.UUID | None = None
    dialogue_type: str
    text: str
    sequence_number: int
    bubble_style: str
    position: dict
    style: dict
    created_at: datetime

    model_config = {"from_attributes": True}


class ComicPageRead(BaseModel):
    id: uuid.UUID
    chapter_id: uuid.UUID
    page_number: int
    page_layout: dict
    rendered_asset_id: uuid.UUID | None = None
    status: str
    revision_number: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ExportCreate(BaseModel):
    format: ExportFormat = ExportFormat.PDF
    export_settings: dict | None = None


class ExportRead(BaseModel):
    id: uuid.UUID
    story_id: uuid.UUID
    user_id: uuid.UUID
    format: ExportFormat
    export_settings: dict
    status: JobStatus
    asset_id: uuid.UUID | None = None
    error_message: str | None = None
    completed_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
