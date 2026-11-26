"""Pydantic schemas for assets, AI jobs, and usage tracking."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.core.models.enums import AssetType, JobStatus, JobType


class AssetRead(BaseModel):
    id: uuid.UUID
    story_id: uuid.UUID
    owner_id: uuid.UUID
    asset_type: AssetType
    storage_provider: str
    storage_key: str
    mime_type: str
    file_size: int | None = None
    width: int | None = None
    height: int | None = None
    metadata_json: dict
    created_at: datetime

    model_config = {"from_attributes": True}


class AIJobRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    story_id: uuid.UUID
    job_type: JobType
    status: JobStatus
    provider: str | None = None
    model_name: str | None = None
    error_message: str | None = None
    retry_count: int
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
