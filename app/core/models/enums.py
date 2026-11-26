"""Shared enumerations used across StoryLua models."""

from enum import Enum


# ---------------------------------------------------------------------------
# Story lifecycle
# ---------------------------------------------------------------------------
class StoryStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class CreationStage(str, Enum):
    DISCOVERY = "discovery"
    CONCEPT = "concept"
    CHARACTERS = "characters"
    WORLDBUILDING = "worldbuilding"
    OUTLINE = "outline"
    CHAPTERS = "chapters"
    STORYBOARD = "storyboard"
    ARTWORK = "artwork"
    EDITING = "editing"
    EXPORT = "export"


class CreationMode(str, Enum):
    GUIDED = "guided"
    ADVANCED = "advanced"


# ---------------------------------------------------------------------------
# Approvals / status
# ---------------------------------------------------------------------------
class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    REVISION_REQUESTED = "revision_requested"


class DecisionStatus(str, Enum):
    PROPOSED = "proposed"
    APPROVED = "approved"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"


# ---------------------------------------------------------------------------
# Collaboration
# ---------------------------------------------------------------------------
class CollaboratorRole(str, Enum):
    OWNER = "owner"
    EDITOR = "editor"
    VIEWER = "viewer"


# ---------------------------------------------------------------------------
# Conversations
# ---------------------------------------------------------------------------
class ConversationRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class MessageType(str, Enum):
    TEXT = "text"
    QUESTION = "question"
    SUGGESTION = "suggestion"
    STRUCTURED_OUTPUT = "structured_output"
    ACTION = "action"


# ---------------------------------------------------------------------------
# Characters
# ---------------------------------------------------------------------------
class CharacterStatus(str, Enum):
    DRAFT = "draft"
    APPROVED = "approved"
    ARCHIVED = "archived"


class CharacterRole(str, Enum):
    PROTAGONIST = "protagonist"
    ANTAGONIST = "antagonist"
    SUPPORTING = "supporting"
    BACKGROUND = "background"


# ---------------------------------------------------------------------------
# Chapters & scenes
# ---------------------------------------------------------------------------
class ChapterStatus(str, Enum):
    DRAFT = "draft"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    APPROVED = "approved"


class SceneStatus(str, Enum):
    DRAFT = "draft"
    READY = "ready"
    APPROVED = "approved"
    IN_PRODUCTION = "in_production"
    COMPLETED = "completed"


# ---------------------------------------------------------------------------
# Panels
# ---------------------------------------------------------------------------
class PanelStatus(str, Enum):
    PLANNED = "planned"
    READY = "ready"
    GENERATING = "generating"
    GENERATED = "generated"
    APPROVED = "approved"
    FAILED = "failed"


# ---------------------------------------------------------------------------
# AI jobs
# ---------------------------------------------------------------------------
class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class JobType(str, Enum):
    STORY_DISCOVERY = "story_discovery"
    CONCEPT_GENERATION = "concept_generation"
    CHARACTER_GENERATION = "character_generation"
    CHARACTER_IMAGE = "character_image"
    OUTLINE_GENERATION = "outline_generation"
    SCENE_GENERATION = "scene_generation"
    STORYBOARD_GENERATION = "storyboard_generation"
    PANEL_IMAGE_GENERATION = "panel_image_generation"
    PANEL_REGENERATION = "panel_regeneration"
    COMIC_RENDER = "comic_render"
    EXPORT = "export"


# ---------------------------------------------------------------------------
# Assets
# ---------------------------------------------------------------------------
class AssetType(str, Enum):
    CHARACTER_IMAGE = "character_image"
    CHARACTER_REFERENCE = "character_reference"
    LOCATION_IMAGE = "location_image"
    PANEL_IMAGE = "panel_image"
    PAGE_IMAGE = "page_image"
    THUMBNAIL = "thumbnail"
    COVER = "cover"
    EXPORT = "export"
    REFERENCE_IMAGE = "reference_image"


# ---------------------------------------------------------------------------
# Publishing / export
# ---------------------------------------------------------------------------
class ExportFormat(str, Enum):
    PDF = "pdf"
    CBZ = "cbz"
    PNG = "png"
    JPEG = "jpeg"


class Visibility(str, Enum):
    PRIVATE = "private"
    UNLISTED = "unlisted"
    PUBLIC = "public"

