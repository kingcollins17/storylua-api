"""Database models for assets, panel asset versions, and AI jobs."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Column, Index, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field

from app.core.models.base import BaseModel
from app.core.models.enums import ApprovalStatus, AssetType, JobStatus, JobType


class Asset(BaseModel, table=True):
    """Metadata for a file stored in object storage (R2)."""

    __tablename__ = "assets"
    __table_args__ = (
        Index("ix_assets_story_type", "story_id", "asset_type"),
    )

    story_id: uuid.UUID = Field(foreign_key="stories.id", index=True)
    owner_id: uuid.UUID = Field(foreign_key="users.id", index=True)
    asset_type: AssetType = Field(index=True)
    storage_provider: str = Field(default="r2")
    storage_key: str = Field(unique=True, index=True)
    mime_type: str
    file_size: int | None = None
    width: int | None = None
    height: int | None = None
    metadata_json: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )


class PanelAsset(BaseModel, table=True):
    """Links a comic panel to one of possibly many asset revisions."""

    __tablename__ = "panel_assets"

    panel_id: uuid.UUID = Field(foreign_key="comic_panels.id", index=True)
    asset_id: uuid.UUID = Field(foreign_key="assets.id", index=True)
    asset_role: str = Field(default="final")
    revision_number: int = Field(default=1)
    is_current: bool = Field(default=False)
    approval_status: ApprovalStatus = Field(default=ApprovalStatus.PENDING)


class AIJob(BaseModel, table=True):
    """Tracks an asynchronous AI generation job."""

    __tablename__ = "ai_jobs"
    __table_args__ = (
        UniqueConstraint("idempotency_key", name="uq_ai_job_idempotency_key"),
        Index("ix_aijob_status_created", "status", "created_at"),
    )

    user_id: uuid.UUID = Field(foreign_key="users.id", index=True)
    story_id: uuid.UUID = Field(foreign_key="stories.id", index=True)
    job_type: JobType = Field(index=True)
    status: JobStatus = Field(default=JobStatus.QUEUED, index=True)
    provider: str | None = None
    model_name: str | None = None

    input_payload: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )
    output_payload: dict | None = Field(
        default=None,
        sa_column=Column(JSONB, nullable=True),
    )

    error_message: str | None = None
    retry_count: int = Field(default=0)
    max_retries: int = Field(default=3)
    idempotency_key: str | None = Field(default=None, unique=True, index=True)

    started_at: datetime | None = None
    completed_at: datetime | None = None


class GenerationUsage(BaseModel, table=True):
    """Per-call cost / token tracking for AI operations."""

    __tablename__ = "generation_usage"
    __table_args__ = (
        Index("ix_genusage_user_created", "user_id", "created_at"),
    )

    user_id: uuid.UUID = Field(foreign_key="users.id", index=True)
    story_id: uuid.UUID = Field(foreign_key="stories.id", index=True)
    job_id: uuid.UUID | None = Field(
        default=None, foreign_key="ai_jobs.id", index=True
    )
    provider: str
    model_name: str
    operation: str
    input_tokens: int = Field(default=0)
    output_tokens: int = Field(default=0)
    image_count: int = Field(default=0)
    estimated_cost: float = Field(default=0)
    actual_cost: float = Field(default=0)
    currency: str = Field(default="USD")

