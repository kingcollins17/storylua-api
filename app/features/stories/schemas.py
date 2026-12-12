"""Consolidated Pydantic schemas for the Stories domain and AI chat."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.core.models.enums import (
    ApprovalStatus,
    ChapterStatus,
    CharacterRole,
    CharacterStatus,
    ConversationRole,
    CreationMode,
    CreationStage,
    DecisionStatus,
    JobStatus,
    JobType,
    MessageType,
    PanelStatus,
    SceneStatus,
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
    creation_mode: CreationMode | None = None
    visibility: Visibility | None = None
    story_settings: dict | None = None


class StoryBrief(BaseModel):
    """Lightweight story representation for list endpoints."""

    id: uuid.UUID
    title: str
    initial_idea: str
    genre: list[str] = Field(default_factory=list)
    status: StoryStatus
    current_stage: CreationStage
    creation_mode: CreationMode
    art_style: str | None = None
    cover_asset_id: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ConceptRead(BaseModel):
    """Story concept representation."""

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
    created_at: datetime

    model_config = {"from_attributes": True}


class CharacterReferenceRead(BaseModel):
    """Character reference image representation."""

    id: uuid.UUID
    character_id: uuid.UUID
    asset_id: uuid.UUID
    asset_url: str | None = None
    reference_type: str
    view_type: str
    is_canonical: bool
    approval_status: ApprovalStatus
    created_at: datetime

    model_config = {"from_attributes": True}


class CharacterReferenceGenerateRequest(BaseModel):
    """Optional overrides when generating a character reference image."""

    prompt_override: str | None = None
    view_type: str = Field(default="portrait", max_length=50)
    steps: int = Field(default=4, ge=1, le=8)
    is_canonical: bool = True


class CharacterRead(BaseModel):
    """Character representation."""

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
    sort_order: int
    references: list[CharacterReferenceRead] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class LocationRead(BaseModel):
    """World location representation."""

    id: uuid.UUID
    world_id: uuid.UUID
    name: str
    description: str | None = None
    location_type: str | None = None
    visual_description: dict
    continuity_notes: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class LoreRead(BaseModel):
    """World lore entry representation."""

    id: uuid.UUID
    world_id: uuid.UUID
    category: str
    title: str
    content: dict
    is_canonical: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class WorldFull(BaseModel):
    """World representation including locations and lore."""

    id: uuid.UUID
    story_id: uuid.UUID
    name: str | None = None
    description: str | None = None
    world_type: str | None = None
    rules: dict
    history: dict
    culture: dict
    technology: dict
    locations: list[LocationRead] = Field(default_factory=list)
    lore: list[LoreRead] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ArcRead(BaseModel):
    """Story arc representation."""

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

    model_config = {"from_attributes": True}


class PanelDialogueRead(BaseModel):
    """Dialogue / speech bubble attached to a comic panel."""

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


class ComicPanelRead(BaseModel):
    """Panel description within a comic page (does not map to an image)."""

    id: uuid.UUID
    page_id: uuid.UUID
    panel_number: int
    description: str
    camera_angle: str | None = None
    camera_distance: str | None = None
    characters_present: list[str]
    actions: list[str]
    expressions: dict
    layout: dict
    continuity_notes: str | None = None
    status: PanelStatus
    approval_status: ApprovalStatus
    dialogue: list[PanelDialogueRead] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ComicPageFull(BaseModel):
    """Comic page mapped 1-to-1 to a scene and directly to a generated image."""

    id: uuid.UUID
    scene_id: uuid.UUID
    chapter_id: uuid.UUID
    page_number: int
    page_layout: dict
    generation_prompt: str | None = None
    rendered_asset_id: uuid.UUID | None = None
    rendered_asset_url: str | None = None
    status: str
    revision_number: int
    panels: list[ComicPanelRead] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ComicPageRenderRequest(BaseModel):
    """Optional overrides when rendering a comic page image."""

    prompt_override: str | None = None
    steps: int = Field(default=4, ge=1, le=8)


class SceneRead(BaseModel):
    """Scene representation including its mapped page and panels."""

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
    page: ComicPageFull | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ChapterFull(BaseModel):
    """Chapter representation including its scenes."""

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
    scenes: list[SceneRead] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ConversationMessageRead(BaseModel):
    """Conversation message representation."""

    id: uuid.UUID
    conversation_id: uuid.UUID
    role: ConversationRole
    message_type: MessageType
    content: str
    structured_data: dict | None = None
    sequence_number: int
    created_at: datetime

    model_config = {"from_attributes": True}


class StoryRead(BaseModel):
    """Core story fields."""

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


class CharacterRelationshipRead(BaseModel):
    """Relationship between two characters."""

    id: uuid.UUID
    story_id: uuid.UUID
    character_a_id: uuid.UUID
    character_b_id: uuid.UUID
    relationship_type: str
    description: str | None = None
    relationship_state: dict
    created_at: datetime

    model_config = {"from_attributes": True}


class DecisionRead(BaseModel):
    """Creative decision recorded for a story."""

    id: uuid.UUID
    story_id: uuid.UUID
    decision_type: str
    decision_key: str
    value: dict
    status: DecisionStatus
    created_at: datetime

    model_config = {"from_attributes": True}


class StoryFull(StoryRead):
    """Complete story model including all sub-parts."""

    concept: ConceptRead | None = None
    characters: list[CharacterRead] = Field(default_factory=list)
    relationships: list[CharacterRelationshipRead] = Field(default_factory=list)
    world: WorldFull | None = None
    arcs: list[ArcRead] = Field(default_factory=list)
    chapters: list[ChapterFull] = Field(default_factory=list)
    decisions: list[DecisionRead] = Field(default_factory=list)


class StoryChatRequest(BaseModel):
    """Payload for messaging the AI story assistant."""

    message: str = Field(min_length=1, max_length=10000)
    mode: CreationMode | None = None


class QueuedJobRead(BaseModel):
    """Summary of a background AIJob queued during a chat turn."""

    job_id: uuid.UUID
    job_type: JobType
    status: JobStatus = JobStatus.QUEUED


class AIJobRead(BaseModel):
    """Full status and result payload for a background AIJob."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    story_id: uuid.UUID
    job_type: JobType
    status: JobStatus
    input_payload: dict = Field(default_factory=dict)
    output_payload: dict | None = None
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class StoryChatResponse(BaseModel):
    """AI response along with the updated full story model."""

    reply: str
    mode: CreationMode
    tool_calls_made: list[str] = Field(default_factory=list)
    jobs: list[QueuedJobRead] = Field(default_factory=list)
    suggested_actions: list[str] = Field(default_factory=list)
    story: StoryFull
