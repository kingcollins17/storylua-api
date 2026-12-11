"""Database models for guided story discovery: conversations, messages, concepts, decisions."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Column, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field

from app.core.models.base import BaseModel
from app.core.models.enums import (
    ApprovalStatus,
    ConversationRole,
    DecisionStatus,
    MessageType,
)


class StoryConversation(BaseModel, table=True):
    """An AI-guided conversation attached to a story."""

    __tablename__ = "story_conversations"

    story_id: uuid.UUID = Field(foreign_key="stories.id", index=True)
    conversation_type: str = Field(default="discovery", index=True)
    title: str | None = None
    is_active: bool = Field(default=True)
    context_snapshot: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )


class ConversationMessage(BaseModel, table=True):
    """A single message in a story conversation."""

    __tablename__ = "conversation_messages"
    __table_args__ = (
        Index("ix_conv_msg_seq", "conversation_id", "sequence_number"),
    )

    conversation_id: uuid.UUID = Field(
        foreign_key="story_conversations.id", index=True
    )
    role: ConversationRole
    message_type: MessageType = Field(default=MessageType.TEXT)
    content: str
    structured_data: dict | None = Field(
        default=None,
        sa_column=Column(JSONB, nullable=True),
    )
    sequence_number: int
    model_name: str | None = None
    token_usage: dict | None = Field(
        default=None,
        sa_column=Column(JSONB, nullable=True),
    )


class StoryConcept(BaseModel, table=True):
    """A versioned snapshot of the AI-generated story concept."""

    __tablename__ = "story_concepts"
    __table_args__ = (
        Index("ix_concept_story_ver", "story_id", "version"),
    )

    story_id: uuid.UUID = Field(foreign_key="stories.id", index=True)
    version: int = Field(default=1)
    is_current: bool = Field(default=True)
    premise: str
    logline: str | None = None
    synopsis: str | None = None
    genre: list[str] = Field(
        default_factory=list,
        sa_column=Column(JSONB, nullable=False, server_default="[]"),
    )
    tone: list[str] = Field(
        default_factory=list,
        sa_column=Column(JSONB, nullable=False, server_default="[]"),
    )
    themes: list[str] = Field(
        default_factory=list,
        sa_column=Column(JSONB, nullable=False, server_default="[]"),
    )
    target_audience: str | None = None
    creative_direction: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )
    approval_status: ApprovalStatus = Field(default=ApprovalStatus.PENDING)
    approved_at: datetime | None = None
    compressed_summary: str | None = None


class StoryDecision(BaseModel, table=True):
    """An explicit creative decision the user approved or rejected."""

    __tablename__ = "story_decisions"
    __table_args__ = (
        Index("ix_decision_story_key", "story_id", "decision_key", "status"),
    )

    story_id: uuid.UUID = Field(foreign_key="stories.id", index=True)
    decision_type: str = Field(index=True)
    decision_key: str = Field(index=True)
    value: dict = Field(sa_column=Column(JSONB, nullable=False))
    status: DecisionStatus = Field(default=DecisionStatus.PROPOSED)
    source_message_id: uuid.UUID | None = Field(
        default=None, foreign_key="conversation_messages.id"
    )
    supersedes_id: uuid.UUID | None = Field(
        default=None, foreign_key="story_decisions.id"
    )
    approved_at: datetime | None = None

