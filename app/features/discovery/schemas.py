"""Pydantic schemas for the Discovery API."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.core.models.enums import (
    ApprovalStatus,
    ConversationRole,
    DecisionStatus,
    MessageType,
)


class DiscoveryStartRequest(BaseModel):
    """Kick off guided story discovery."""

    pass


class DiscoveryRespondRequest(BaseModel):
    """User's answer to a discovery question."""

    content: str = Field(min_length=1, max_length=5000)
    structured_data: dict | None = None


class ConversationMessageRead(BaseModel):
    """A single conversation message."""

    id: uuid.UUID
    conversation_id: uuid.UUID
    role: ConversationRole
    message_type: MessageType
    content: str
    structured_data: dict | None = None
    sequence_number: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationRead(BaseModel):
    """Conversation header with its messages."""

    id: uuid.UUID
    story_id: uuid.UUID
    conversation_type: str
    title: str | None = None
    is_active: bool
    messages: list[ConversationMessageRead] = []
    created_at: datetime

    model_config = {"from_attributes": True}


class ConceptRead(BaseModel):
    """A versioned story concept."""

    id: uuid.UUID
    story_id: uuid.UUID
    version: int
    is_current: bool
    premise: str
    logline: str | None = None
    synopsis: str | None = None
    genre: list[str]
    tone: list[str]
    themes: list[str]
    target_audience: str | None = None
    creative_direction: dict
    approval_status: ApprovalStatus
    approved_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ConceptUpdate(BaseModel):
    """Editable fields on a concept."""

    premise: str | None = None
    logline: str | None = None
    synopsis: str | None = None
    genre: list[str] | None = None
    tone: list[str] | None = None
    themes: list[str] | None = None
    target_audience: str | None = None
    creative_direction: dict | None = None


class DecisionRead(BaseModel):
    """A creative decision record."""

    id: uuid.UUID
    story_id: uuid.UUID
    decision_type: str
    decision_key: str
    value: dict
    status: DecisionStatus
    approved_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
