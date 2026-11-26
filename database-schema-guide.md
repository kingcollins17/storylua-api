Let's design StoryLua's database as if we're preparing to build the actual backend, not just drawing a conceptual schema.

The goal is to support the full journey:

**An idea → guided discovery → story concept → characters → world → plot → chapters → scenes → storyboard → comic panels → illustrations → editing → export.**

I'd use PostgreSQL as the source of truth, SQLModel for models, Alembic for migrations, and Cloudflare R2 for generated images and exports.

The important architectural decision is that StoryLua is not merely storing generated content. It is storing a **creative project with a history, approvals, dependencies and asynchronous production jobs**.

# **1. Database architecture**

## **StoryLua data architecture**

**User & ownership**

Users · Stories · Collaborators

**Creative development**

Discovery · Decisions · Story concepts · Characters · World building · Plot

**Story production**

Chapters · Scenes · Storyboards · Panels · Dialogue · Artwork

**Assets & production tracking**

AI jobs · Asset storage · Versions · Costs · Exports

I'd split the schema into functional domains. Not separate databases, just logically organized tables within the same PostgreSQL database.

| Domain           | Responsibility                                       |
| ---------------- | ---------------------------------------------------- |
| Identity         | Users, authentication, profiles                      |
| Projects         | Stories, project configuration, collaborators        |
| Discovery        | AI-guided idea development                           |
| Narrative        | Story concepts, decisions, outline, arcs             |
| Characters       | Character profiles, relationships, visual references |
| Worldbuilding    | Locations, lore, rules and objects                   |
| Story production | Chapters, scenes, storyboards, panels                |
| Media            | Assets, images, generated content                    |
| AI operations    | Jobs, model usage, prompts                           |
| Publishing       | Comic pages, exports, publishing                     |
| Billing (future) | Credits, transactions, subscription records          |

# **2. Entity relationship diagram**

This is the main data model. We'll use UUIDs for identifiers, timestamps for auditability, JSONB for flexible AI structures, and relational foreign keys for core entities.

\#chatgpt-mermaid-\_r_224\_{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;fill:rgb(237, 237, 237);}@keyframes edge-animation-frame{from{stroke-dashoffset:0;}}@keyframes dash{to{stroke-dashoffset:0;}}#chatgpt-mermaid-\_r_224\_ .edge-animation-slow{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 50s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-\_r_224\_ .edge-animation-fast{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 20s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-\_r_224\_ .error-icon{fill:rgb(48, 48, 48);}#chatgpt-mermaid-\_r_224\_ .error-text{fill:rgb(237, 237, 237);stroke:rgb(237, 237, 237);}#chatgpt-mermaid-\_r_224\_ .edge-thickness-normal{stroke-width:1px;}#chatgpt-mermaid-\_r_224\_ .edge-thickness-thick{stroke-width:3.5px;}#chatgpt-mermaid-\_r_224\_ .edge-pattern-solid{stroke-dasharray:0;}#chatgpt-mermaid-\_r_224\_ .edge-thickness-invisible{stroke-width:0;fill:none;}#chatgpt-mermaid-\_r_224\_ .edge-pattern-dashed{stroke-dasharray:3;}#chatgpt-mermaid-\_r_224\_ .edge-pattern-dotted{stroke-dasharray:2;}#chatgpt-mermaid-\_r_224\_ .marker{fill:rgb(175, 175, 175);stroke:rgb(175, 175, 175);}#chatgpt-mermaid-\_r_224\_ .marker.cross{stroke:rgb(175, 175, 175);}#chatgpt-mermaid-\_r_224\_ svg{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;}#chatgpt-mermaid-\_r_224\_ p{margin:0;}#chatgpt-mermaid-\_r_224\_ .entityBox{fill:rgb(9, 23, 44);stroke:rgb(31, 78, 148);}#chatgpt-mermaid-\_r_224\_ .relationshipLabelBox{fill:rgb(48, 48, 48);opacity:0.7;background-color:rgb(48, 48, 48);}#chatgpt-mermaid-\_r_224\_ .relationshipLabelBox rect{opacity:0.5;}#chatgpt-mermaid-\_r_224\_ .labelBkg{background-color:rgba(48, 48, 48, 0.5);}#chatgpt-mermaid-\_r_224\_ .edgeLabel{background-color:rgb(0, 0, 0);}#chatgpt-mermaid-\_r_224\_ .edgeLabel .label rect{fill:rgb(0, 0, 0);}#chatgpt-mermaid-\_r_224\_ .edgeLabel .label text{fill:rgb(237, 237, 237);}#chatgpt-mermaid-\_r_224\_ .edgeLabel .label{fill:rgb(31, 78, 148);font-size:14px;}#chatgpt-mermaid-\_r_224\_ .label{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";color:rgb(237, 237, 237);}#chatgpt-mermaid-\_r_224\_ .edge-pattern-dashed{stroke-dasharray:8,8;}#chatgpt-mermaid-\_r_224\_ .node rect,#chatgpt-mermaid-\_r_224\_ .node circle,#chatgpt-mermaid-\_r_224\_ .node ellipse,#chatgpt-mermaid-\_r_224\_ .node polygon{fill:rgb(9, 23, 44);stroke:rgb(31, 78, 148);stroke-width:1px;}#chatgpt-mermaid-\_r_224\_ .relationshipLine{stroke:rgb(175, 175, 175);stroke-width:1px;fill:none;}#chatgpt-mermaid-\_r_224\_ .marker{fill:none!important;stroke:rgb(175, 175, 175)!important;stroke-width:1;}#chatgpt-mermaid-\_r_224\_ [data-look=neo].labelBkg{background-color:rgba(48, 48, 48, 0.5);}#chatgpt-mermaid-\_r_224\_ .node .neo-node{stroke:rgb(31, 78, 148);}#chatgpt-mermaid-\_r_224\_ [data-look="neo"].node rect,#chatgpt-mermaid-\_r_224\_ [data-look="neo"].cluster rect,#chatgpt-mermaid-\_r_224\_ [data-look="neo"].node polygon{stroke:url(#chatgpt-mermaid-\_r_224\_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_224\_ [data-look="neo"].swimlane.cluster rect{filter:none;}#chatgpt-mermaid-\_r_224\_ [data-look="neo"].node path{stroke:url(#chatgpt-mermaid-\_r_224\_-gradient);stroke-width:1px;}#chatgpt-mermaid-\_r_224\_ [data-look="neo"].node .outer-path{filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_224\_ [data-look="neo"].node .neo-line path{stroke:rgb(31, 78, 148);filter:none;}#chatgpt-mermaid-\_r_224\_ [data-look="neo"].node circle{stroke:url(#chatgpt-mermaid-\_r_224\_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_224\_ [data-look="neo"].node circle .state-start{fill:#000000;}#chatgpt-mermaid-\_r_224\_ [data-look="neo"].icon-shape .icon{fill:url(#chatgpt-mermaid-\_r_224\_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_224\_ [data-look="neo"].icon-shape .icon-neo path{stroke:url(#chatgpt-mermaid-\_r_224\_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_224\_ :root{--mermaid-font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";}USERSTORYSTORY_COLLABORATORSTORY_VERSIONSTORY_CONVERSATIONCONVERSATION_MESSAGESTORY_DECISIONSTORY_CONCEPTCHARACTERWORLDSTORY_ARCCHAPTERCHARACTER_REFERENCECHARACTER_RELATIONSHIPWORLD_LOCATIONWORLD_LORESCENESTORYBOARDSTORYBOARD_PANELCOMIC_PANELPANEL_DIALOGUEPANEL_ASSETAI_JOBASSETCOMIC_EXPORTSTORY_BIBLEownsparticipateshasversionscontainscontainsrecordsdevelopscontainscontainscontainscontainshasrelatescontainscontainscontainshascontainsproducescontainsproducestriggersownsexportsmaintains

Some relationships here will have additional junction tables or version relationships in the actual implementation.

# **3. Enumerations**

Enums prevent status fields from becoming inconsistent strings across your application.

For example, we don't want one endpoint saving `"completed"` and another saving `"done"` for the same job state.

I'd create these enums.

| Enum               | Values                                                                                                                                                                                                                          |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `StoryStatus`      | `DRAFT`, `ACTIVE`, `PAUSED`, `COMPLETED`, `ARCHIVED`                                                                                                                                                                            |
| `CreationStage`    | `DISCOVERY`, `CONCEPT`, `CHARACTERS`, `WORLDBUILDING`, `OUTLINE`, `CHAPTERS`, `STORYBOARD`, `ARTWORK`, `EDITING`, `EXPORT`                                                                                                      |
| `ApprovalStatus`   | `PENDING`, `APPROVED`, `REJECTED`, `REVISION_REQUESTED`                                                                                                                                                                         |
| `CollaboratorRole` | `OWNER`, `EDITOR`, `VIEWER`                                                                                                                                                                                                     |
| `ConversationRole` | `USER`, `ASSISTANT`, `SYSTEM`                                                                                                                                                                                                   |
| `MessageType`      | `TEXT`, `QUESTION`, `SUGGESTION`, `STRUCTURED_OUTPUT`, `ACTION`                                                                                                                                                                 |
| `DecisionStatus`   | `PROPOSED`, `APPROVED`, `REJECTED`, `SUPERSEDED`                                                                                                                                                                                |
| `CharacterStatus`  | `DRAFT`, `APPROVED`, `ARCHIVED`                                                                                                                                                                                                 |
| `CharacterRole`    | `PROTAGONIST`, `ANTAGONIST`, `SUPPORTING`, `BACKGROUND`                                                                                                                                                                         |
| `ChapterStatus`    | `DRAFT`, `IN_PROGRESS`, `COMPLETED`, `APPROVED`                                                                                                                                                                                 |
| `SceneStatus`      | `DRAFT`, `READY`, `APPROVED`, `IN_PRODUCTION`, `COMPLETED`                                                                                                                                                                      |
| `PanelStatus`      | `PLANNED`, `READY`, `GENERATING`, `GENERATED`, `APPROVED`, `FAILED`                                                                                                                                                             |
| `JobStatus`        | `QUEUED`, `RUNNING`, `SUCCEEDED`, `FAILED`, `CANCELLED`                                                                                                                                                                         |
| `JobType`          | `STORY_DISCOVERY`, `CONCEPT_GENERATION`, `CHARACTER_GENERATION`, `CHARACTER_IMAGE`, `OUTLINE_GENERATION`, `SCENE_GENERATION`, `STORYBOARD_GENERATION`, `PANEL_IMAGE_GENERATION`, `PANEL_REGENERATION`, `COMIC_RENDER`, `EXPORT` |
| `AssetType`        | `CHARACTER_IMAGE`, `CHARACTER_REFERENCE`, `LOCATION_IMAGE`, `PANEL_IMAGE`, `PAGE_IMAGE`, `THUMBNAIL`, `COVER`, `EXPORT`, `REFERENCE_IMAGE`                                                                                      |
| `ExportFormat`     | `PDF`, `CBZ`, `PNG`, `JPEG`                                                                                                                                                                                                     |
| `Visibility`       | `PRIVATE`, `UNLISTED`, `PUBLIC`                                                                                                                                                                                                 |

I'd use native PostgreSQL enums for the relatively stable statuses. For values that will frequently change, such as AI model names or art styles, I'd use normal columns or separate tables rather than database enums.

# **4. Database models**

I'll organize these into modules so the backend doesn't become one 2,000-line `models.py`.

```
app/
├── models/
│   ├── __init__.py
│   ├── base.py
│   ├── enums.py
│   ├── user.py
│   ├── story.py
│   ├── discovery.py
│   ├── narrative.py
│   ├── character.py
│   ├── world.py
│   ├── production.py
│   ├── asset.py
│   └── ai_job.py
├── db/
│   ├── session.py
│   └── migrations/
├── api/
├── services/
└── workers/
```

## **A. Base model and shared fields**

Every entity should have a UUID, creation timestamp and update timestamp.

```
# app/models/base.pyimport uuidfrom datetime import datetime, timezonefrom sqlalchemy import DateTimefrom sqlalchemy.orm import DeclarativeBasefrom sqlalchemy.orm import declared_attrfrom sqlmodel import SQLModel, Fielddef utc_now():    return datetime.now(timezone.utc)class Base(SQLModel):    passclass TimestampMixin:    created_at: datetime = Field(        default_factory=utc_now,        sa_type=DateTime(timezone=True),        nullable=False,    )    updated_at: datetime = Field(        default_factory=utc_now,        sa_type=DateTime(timezone=True),        nullable=False,    )class UUIDMixin:    id: uuid.UUID = Field(
```

For the actual SQLModel models, we can combine the shared mixins with the models. We'll also use SQLAlchemy `onupdate` to ensure `updated_at` is automatically updated when records change.

## **B. Enums**

```
# app/models/enums.pyfrom enum import Enumclass StoryStatus(str, Enum):    DRAFT = "draft"    ACTIVE = "active"    PAUSED = "paused"    COMPLETED = "completed"    ARCHIVED = "archived"class CreationStage(str, Enum):    DISCOVERY = "discovery"    CONCEPT = "concept"    CHARACTERS = "characters"    WORLDBUILDING = "worldbuilding"    OUTLINE = "outline"    CHAPTERS = "chapters"    STORYBOARD = "storyboard"    ARTWORK = "artwork"    EDITING = "editing"    EXPORT = "export"class ApprovalStatus(str, Enum):    PENDING = "pending"    APPROVED = "approved"    REJECTED = "rejected"    REVISION_REQUESTED = "revision_requested"class CollaboratorRole(str, Enum):    OWNER = "owner"
```

# **5. Users and stories**

These are the foundational tables.

## **Users**

```
# app/models/user.pyimport uuidfrom datetime import datetimefrom sqlmodel import SQLModel, Fieldclass User(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "users"    email: str = Field(        unique=True,        index=True,        max_length=255,    )    username: str | None = Field(        default=None,        max_length=50,        unique=True,        index=True,    )    display_name: str | None = Field(        default=None,        max_length=100,    )    avatar_url: str | None = None    is_active: bool = Field(default=True)    # External authentication provider identifier    auth_provider: str | None = Field(default=None)    auth_provider_id: str | None = Field(default=None)
```

If you're using Firebase Auth, Google Sign-In, Apple Sign-In or another identity provider, you don't need to store passwords in this table. Store the provider's stable user identifier and use that for authentication mapping.

## **Stories**

The `stories` table is the central entity.

```
# app/models/story.pyimport uuidfrom sqlmodel import SQLModel, Fieldfrom sqlalchemy import Columnfrom sqlalchemy.dialects.postgresql import JSONBclass Story(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "stories"    owner_id: uuid.UUID = Field(        foreign_key="users.id",        index=True,    )    title: str = Field(        default="Untitled Story",        max_length=255,    )    initial_idea: str    logline: str | None = None    synopsis: str | None = None    genre: list[str] = Field(        default_factory=list,        sa_column=Column(JSONB, nullable=False),    )    tone: list[str] = Field(        default_factory=list,        sa_column=Column(JSONB, nullable=False),    )
```

### **Why have both&#x20;**`initial_idea`**,&#x20;**`logline`**&#x20;and&#x20;**`synopsis`**?**

They serve different purposes.

- `initial_idea`: exactly what the user originally imagined.
- `logline`: a one-sentence pitch for the story.
- `synopsis`: a longer summary of the story.

We never overwrite the user's initial idea just because the AI has developed it further.

The `story_settings` JSONB field can contain flexible settings such as:

```
{
  "panel_reading_direction": "left_to_right",
  "default_page_layout": "comic_page",
  "character_consistency": "high",
  "content_preferences": {
    "violence": "moderate",
    "romance": "allowed",
    "horror": "allowed"
  },
  "generation_preferences": {
    "auto_generate_images": false,
    "generate_preview_first": true
  }
}
```

These are configurable and can evolve without needing new database columns for every preference.

## **Story collaborators**

We may not need collaborative editing in the first MVP, but I would establish the table because ownership and permissions are important.

```
class StoryCollaborator(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "story_collaborators"    story_id: uuid.UUID = Field(        foreign_key="stories.id",        index=True,    )    user_id: uuid.UUID = Field(        foreign_key="users.id",        index=True,    )    role: CollaboratorRole = Field(        default=CollaboratorRole.VIEWER,    )
```

We should add a unique constraint on `(story_id, user_id)` so the same user can't be added multiple times.

# **6. Guided discovery and conversation**

This part powers the experience where StoryLua asks questions and helps the user develop their idea.

We need to save the conversation, but we also need to save the structured results of that conversation separately.

**Conversation history is not the story database.**

## **Story conversations**

```
# app/models/discovery.pyclass StoryConversation(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "story_conversations"    story_id: uuid.UUID = Field(        foreign_key="stories.id",        index=True,    )    conversation_type: str = Field(        default="discovery",        index=True,    )    title: str | None = None    is_active: bool = Field(default=True)    context_snapshot: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )
```

A project might have several conversations:

- Initial idea discovery.
- Character development.
- Worldbuilding.
- Plot development.
- Revision of Chapter 1.

Rather than one endless conversation, I'd organize them by creative task.

## **Conversation messages**

```
class ConversationMessage(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "conversation_messages"    conversation_id: uuid.UUID = Field(        foreign_key="story_conversations.id",        index=True,    )    role: ConversationRole    message_type: MessageType = Field(        default=MessageType.TEXT,    )    content: str    structured_data: dict | None = Field(        default=None,        sa_column=Column(JSONB, nullable=True),    )    sequence_number: int    model_name: str | None = None    token_usage: dict | None = Field(        default=None,        sa_column=Column(JSONB, nullable=True),    )
```

`structured_data` is useful when the assistant message contains an interactive question, choices, a proposed character or an outline.

For example, rather than saving only:

> How old should your protagonist be?

You can save the interactive question payload:

```
{
  "question_id": "protagonist_age",
  "input_type": "single_choice",
  "options": [
    {"label": "10–13", "value": "young"},
    {"label": "14–17", "value": "teen"},
    {"label": "18+", "value": "adult"}
  ],
  "allow_custom": true
}
```

Flutter renders the appropriate UI from this payload.

This makes the conversational interface much more dynamic.

## **Story concepts**

The discovery workflow should produce a structured concept that can be reviewed and revised.

```
class StoryConcept(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "story_concepts"    story_id: uuid.UUID = Field(        foreign_key="stories.id",        index=True,    )    version: int = Field(default=1)    premise: str    logline: str | None = None    synopsis: str | None = None    genre: list[str] = Field(        default_factory=list,        sa_column=Column(JSONB, nullable=False),    )    tone: list[str] = Field(        default_factory=list,        sa_column=Column(JSONB, nullable=False),    )    themes: list[str] = Field(        default_factory=list,        sa_column=Column(JSONB, nullable=False),    )    target_audience: str | None = None    creative_direction: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),
```

Why versions?

The user may initially approve a fantasy story and later decide to turn it into science fiction. We shouldn't destroy the previous concept. We can create version 2, mark it current and retain version 1.

## **Story decisions**

This table is one of my favorite additions to the design.

It records decisions the user explicitly approved.

```
class StoryDecision(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "story_decisions"    story_id: uuid.UUID = Field(        foreign_key="stories.id",        index=True,    )    decision_type: str = Field(index=True)    decision_key: str = Field(index=True)    value: dict = Field(        sa_column=Column(JSONB, nullable=False),    )    status: DecisionStatus = Field(        default=DecisionStatus.PROPOSED,    )    source_message_id: uuid.UUID | None = Field(        default=None,        foreign_key="conversation_messages.id",    )    supersedes_id: uuid.UUID | None = Field(        default=None,        foreign_key="story_decisions.id",    )    approved_at: datetime | None = None
```

Example records:

| Decision key       | Approved value           |
| ------------------ | ------------------------ |
| `genre`            | Dark fantasy             |
| `tone`             | Emotional and mysterious |
| `protagonist_age`  | 15                       |
| `protagonist_name` | Ethan                    |
| `shadow_identity`  | Ancient guardian         |
| `ending_type`      | Bittersweet              |

This helps prevent the AI from randomly changing things it already established.

## **Story versions**

```
class StoryVersion(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "story_versions"    story_id: uuid.UUID = Field(        foreign_key="stories.id",        index=True,    )    version_number: int    snapshot: dict = Field(        sa_column=Column(JSONB, nullable=False),    )    change_summary: str | None = None    created_by: uuid.UUID | None = Field(        default=None,        foreign_key="users.id",    )
```

A snapshot could contain the concept, approved decisions, outline, characters and other project state at the time the snapshot was created.

# **7. Characters and character consistency**

Characters deserve their own domain because they're one of the most important parts of AI comic generation.

## **Characters**

```
# app/models/character.pyclass Character(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "characters"    story_id: uuid.UUID = Field(        foreign_key="stories.id",        index=True,    )    name: str = Field(max_length=150)    role: CharacterRole = Field(        default=CharacterRole.SUPPORTING,    )    status: CharacterStatus = Field(        default=CharacterStatus.DRAFT,        index=True,    )    age: int | None = None    short_description: str | None = None    backstory: str | None = None    personality: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )    appearance: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )
```

### **Example&#x20;**`appearance`

```
{
  "physical": {
    "hair": "short curly black hair",
    "eyes": "dark brown",
    "skin_tone": "medium brown",
    "height": "average",
    "build": "slim",
    "distinctive_features": [
      "small scar above left eyebrow"
    ]
  },
  "default_outfit": {
    "top": "oversized black hoodie",
    "bottom": "dark jeans",
    "shoes": "white sneakers"
  }
}
```

### **Example&#x20;**`personality`

```
{
  "traits": [
    "curious",
    "introverted",
    "observant",
    "sarcastic"
  ],
  "strengths": [
    "intelligence",
    "quick thinking"
  ],
  "weaknesses": [
    "fear of abandonment",
    "overthinking"
  ],
  "fears": [
    "losing his family"
  ],
  "likes": ["music", "science"],
  "dislikes": ["being lied to"]
}
```

### **Example&#x20;**`continuity_rules`

```
{
  "must_preserve": [
    "scar above left eyebrow",
    "short curly black hair",
    "dark brown eyes"
  ],
  "default_outfit": "black hoodie and dark jeans",
  "age_appearance": "15-year-old teenager",
  "prohibited_changes": [
    "Do not change his age appearance",
    "Do not remove his scar"
  ]
}
```

The JSON structures are deliberately flexible because character attributes vary by genre and character.

A fantasy character may have magical abilities. A sci-fi character may have implants. A detective may have forensic skills. We don't want to keep adding columns for every possible attribute.

## **Character references**

Every generated character image is an asset, but the character-reference table tracks which images have a specific role in maintaining identity.

```
class CharacterReference(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "character_references"    character_id: uuid.UUID = Field(        foreign_key="characters.id",        index=True,    )    asset_id: uuid.UUID = Field(        foreign_key="assets.id",        index=True,    )    reference_type: str = Field(        default="canonical",    )    view_type: str = Field(        default="portrait",    )    is_canonical: bool = Field(default=False)    approval_status: ApprovalStatus = Field(        default=ApprovalStatus.PENDING,    )    generation_metadata: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )
```

We can have multiple reference types:

- Portrait.
- Full body.
- Character turnaround.
- Expressions.
- Outfit variations.
- Canonical reference.

A character can have multiple approved references.

## **Character relationships**

For example, Ethan and his shadow have a relationship, but the shadow might also be a separate character entity.

```
class CharacterRelationship(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "character_relationships"    story_id: uuid.UUID = Field(        foreign_key="stories.id",        index=True,    )    character_a_id: uuid.UUID = Field(        foreign_key="characters.id",        index=True,    )    character_b_id: uuid.UUID = Field(        foreign_key="characters.id",        index=True,    )    relationship_type: str    description: str | None = None    relationship_state: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )
```

Examples: siblings, enemies, guardian, mentor, love interest, allies, secret identity.

# **8. Worldbuilding**

I would make worldbuilding optional in the guided flow.

StoryLua shouldn't force a user creating a slice-of-life romance to invent a 50-page world bible.

But for fantasy and science fiction, it becomes very useful.

## **Worlds**

```
# app/models/world.pyclass World(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "worlds"    story_id: uuid.UUID = Field(        foreign_key="stories.id",        unique=True,    )    name: str | None = None    description: str | None = None    world_type: str | None = None    rules: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )    history: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )    culture: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )    technology: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )
```

Not every story has magic or technology, hence these flexible structures.

## **World locations**

```
class WorldLocation(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "world_locations"    world_id: uuid.UUID = Field(        foreign_key="worlds.id",        index=True,    )    name: str    description: str | None = None    location_type: str | None = None    visual_description: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )    continuity_notes: str | None = None    reference_asset_id: uuid.UUID | None = Field(        default=None,        foreign_key="assets.id",    )
```

## **World lore**

```
class WorldLore(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "world_lore"    world_id: uuid.UUID = Field(        foreign_key="worlds.id",        index=True,    )    category: str    title: str    content: dict = Field(        sa_column=Column(JSONB, nullable=False),    )    is_canonical: bool = Field(default=True)
```

This allows the AI to reference established world rules rather than inventing new ones every time.

# **9. Plot, chapters and scenes**

The narrative structure needs to be relational because ordering, relationships and editing are important.

## **Story arcs**

```
# app/models/narrative.pyclass StoryArc(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "story_arcs"    story_id: uuid.UUID = Field(        foreign_key="stories.id",        index=True,    )    title: str    arc_type: str = "main"    description: str | None = None    beginning: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )    middle: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )    ending: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )    status: ApprovalStatus = Field(        default=ApprovalStatus.PENDING,    )    sort_order: int = Field(default=0)
```

A story could have:

- Main arc.
- Character arc.
- Romance arc.
- Mystery arc.
- Villain arc.

## **Chapters**

```
class Chapter(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "chapters"    story_id: uuid.UUID = Field(        foreign_key="stories.id",        index=True,    )    arc_id: uuid.UUID | None = Field(        default=None,        foreign_key="story_arcs.id",    )    title: str    chapter_number: int    synopsis: str | None = None    opening_hook: str | None = None    closing_hook: str | None = None    status: ChapterStatus = Field(        default=ChapterStatus.DRAFT,        index=True,    )    approval_status: ApprovalStatus = Field(        default=ApprovalStatus.PENDING,    )    metadata_json: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )
```

The chapter number should be unique within a story.

## **Scenes**

```
class Scene(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "scenes"    chapter_id: uuid.UUID = Field(        foreign_key="chapters.id",        index=True,    )    title: str    scene_number: int    synopsis: str | None = None    location_id: uuid.UUID | None = Field(        default=None,        foreign_key="world_locations.id",    )    status: SceneStatus = Field(        default=SceneStatus.DRAFT,        index=True,    )    approval_status: ApprovalStatus = Field(        default=ApprovalStatus.PENDING,    )    content: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )    emotional_tone: str | None = None    continuity_notes: str | None = None
```

The `content` field might contain:

```
{
  "goal": "Reveal that the shadow is alive",
  "conflict": "Ethan cannot explain what he sees",
  "events": [
    {
      "sequence": 1,
      "description": "Ethan walks home."
    },
    {
      "sequence": 2,
      "description": "His shadow stops moving."
    },
    {
      "sequence": 3,
      "description": "The shadow points behind him."
    }
  ],
  "dialogue": [
    {
      "character_id": "uuid-here",
      "text": "Why are you doing that?"
    }
  ],
  "scene_outcome": "Ethan realizes his shadow has a mind of its own."
}
```

I'd keep scene events and dialogue in JSONB initially. If later we need advanced querying, script editing, dialogue search or analytics, we can normalize them into additional tables.

# **10. Storyboard and comic production**

This is where the narrative becomes visual.

I'd keep storyboard panels and final comic panels conceptually separate.

A storyboard is the plan. A comic panel is the produced visual.

## **Storyboards**

```
# app/models/production.pyclass Storyboard(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "storyboards"    scene_id: uuid.UUID = Field(        foreign_key="scenes.id",        index=True,    )    version: int = Field(default=1)    title: str | None = None    notes: str | None = None    approval_status: ApprovalStatus = Field(        default=ApprovalStatus.PENDING,    )    is_current: bool = Field(default=True)    generation_metadata: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )
```

A scene can have multiple storyboard versions.

This is useful if the user says:

"Let's change this scene. Instead of five panels, make it eight and add more suspense."

We create a new storyboard version instead of destroying the approved one.

## **Storyboard panels**

```
class StoryboardPanel(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "storyboard_panels"    storyboard_id: uuid.UUID = Field(        foreign_key="storyboards.id",        index=True,    )    panel_number: int    description: str    camera_angle: str | None = None    camera_distance: str | None = None    composition: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )    characters_present: list[str] = Field(        default_factory=list,        sa_column=Column(JSONB, nullable=False),    )    actions: list[str] = Field(        default_factory=list,        sa_column=Column(JSONB, nullable=False),    )    expressions: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )
```

This storyboard panel is the specification the image generation worker will use.

## **Comic panels**

The final generated panels should be separate entities.

```
class ComicPanel(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "comic_panels"    scene_id: uuid.UUID = Field(        foreign_key="scenes.id",        index=True,    )    storyboard_panel_id: uuid.UUID | None = Field(        default=None,        foreign_key="storyboard_panels.id",        index=True,    )    panel_number: int    status: PanelStatus = Field(        default=PanelStatus.PLANNED,        index=True,    )    approval_status: ApprovalStatus = Field(        default=ApprovalStatus.PENDING,    )    current_asset_id: uuid.UUID | None = Field(        default=None,        foreign_key="assets.id",    )    layout: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )    generation_prompt: str | None = None
```

A panel might have a `layout` structure:

```
{
  "width_ratio": 1.0,
  "height_ratio": 1.0,
  "shape": "square",
  "position": {
    "row": 1,
    "column": 1
  },
  "border": {
    "style": "solid",
    "width": 3
  }
}
```

This allows your comic renderer to assemble panels into pages.

# **11. Dialogue, speech bubbles and panel editing**

For an MVP, storyboard dialogue can be stored as JSON, but I'd normalize final dialogue into its own table because the comic editor will need to edit, reorder and style speech bubbles independently of illustrations.

## **Panel dialogue**

```
class PanelDialogue(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "panel_dialogue"    panel_id: uuid.UUID = Field(        foreign_key="comic_panels.id",        index=True,    )    character_id: uuid.UUID | None = Field(        default=None,        foreign_key="characters.id",    )    dialogue_type: str = "speech"    text: str    sequence_number: int    bubble_style: str = "normal"    position: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )    style: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )
```

`dialogue_type` could represent:

- Speech.
- Thought.
- Narration.
- Sound effect.

The `position` and `style` JSONB fields let the editor store bubble placement, tail direction, font size, shape, alignment and other attributes.

For example:

```
{
  "x": 0.72,
  "y": 0.15,
  "width": 0.25,
  "height": 0.2,
  "tail_direction": "bottom_left"
}
```

I recommend using normalized coordinates from 0 to 1 instead of pixel coordinates. That makes speech-bubble positions independent of image resolution.

# **12. Assets and image storage**

This is a very important part of the architecture.

The database should never contain the actual image bytes.

Use R2 for storing:

- Character illustrations.
- Character reference sheets.
- Scene references.
- Generated panels.
- Comic covers.
- Thumbnails.
- Final PDF/CBZ exports.

The database stores metadata and the asset's storage key.

## **Assets**

```
# app/models/asset.pyclass Asset(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "assets"    story_id: uuid.UUID = Field(        foreign_key="stories.id",        index=True,    )    owner_id: uuid.UUID = Field(        foreign_key="users.id",        index=True,    )    asset_type: AssetType = Field(        index=True,    )    storage_provider: str = Field(        default="r2",    )    storage_key: str = Field(        unique=True,        index=True,    )    mime_type: str    file_size: int | None = None    width: int | None = None    height: int | None = None
```

Example asset metadata:

```
{
  "model": "image-model-name",
  "prompt_version": "3",
  "generation_seed": 123456,
  "art_style": "dark fantasy manga",
  "character_ids": ["character-uuid"],
  "scene_id": "scene-uuid",
  "panel_id": "panel-uuid",
  "generation_parameters": {
    "aspect_ratio": "3:4",
    "quality": "high"
  }
}
```

`storage_key` could look like:

```
users/{user_id}/stories/{story_id}/characters/{character_id}/references/{asset_id}.webp

users/{user_id}/stories/{story_id}/chapters/{chapter_id}/panels/{panel_id}/v1.webp

users/{user_id}/stories/{story_id}/exports/{export_id}/comic.pdf
```

I'd avoid saving permanent public URLs in the database if the storage bucket is private.

Instead, save the key and generate signed URLs when the application needs to serve the image. This makes storage migrations and security much easier.

## **Panel assets**

A panel may eventually contain multiple assets: the background, foreground, illustration, alternate versions or a cleaned-up final image.

```
class PanelAsset(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "panel_assets"    panel_id: uuid.UUID = Field(        foreign_key="comic_panels.id",        index=True,    )    asset_id: uuid.UUID = Field(        foreign_key="assets.id",        index=True,    )    asset_role: str = "final"    revision_number: int = Field(default=1)    is_current: bool = Field(default=False)    approval_status: ApprovalStatus = Field(        default=ApprovalStatus.PENDING,    )
```

This means regenerating a panel doesn't have to overwrite its previous illustration. We can preserve previous versions and let the user revert.

# **13. AI generation jobs**

AI image generation can take seconds or minutes, fail, time out, hit provider rate limits or need retries.

Therefore, it shouldn't run inside the HTTP request that the Flutter app is waiting on.

We need a dedicated jobs table.

## **AI jobs**

```
# app/models/ai_job.pyclass AIJob(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "ai_jobs"    user_id: uuid.UUID = Field(        foreign_key="users.id",        index=True,    )    story_id: uuid.UUID = Field(        foreign_key="stories.id",        index=True,    )    job_type: JobType = Field(        index=True,    )    status: JobStatus = Field(        default=JobStatus.QUEUED,        index=True,    )    provider: str | None = None    model_name: str | None = None    input_payload: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )    output_payload: dict | None = Field(        default=None,        sa_column=Column(JSONB, nullable=True),
```

### **Why&#x20;**`input_payload`**&#x20;and&#x20;**`output_payload`**?**

These make AI jobs auditable.

For a panel image generation job, `input_payload` could store:

- Original panel description.
- Prompt.
- Character references.
- Style reference.
- Model parameters.
- Story context.

`output_payload` could store:

- Generated asset ID.
- Provider response metadata.
- Image dimensions.
- Model response ID.

This becomes incredibly useful when debugging a generation that looks wrong.

### **Why&#x20;**`idempotency_key`**?**

Imagine the user clicks "Generate" twice because the UI freezes.

Or your worker retries after a timeout but the original provider call actually succeeded.

Idempotency helps prevent accidentally generating and charging for the same operation twice.

For example:

```
story_id: ...
panel_id: ...
revision: 2
operation: panel_image_generation
```

This can form a unique idempotency key for a generation attempt.

# **14. Generation usage and cost tracking**

I would track costs separately from jobs because a job can involve multiple AI calls.

For example, generating one comic scene may involve:

- One LLM call for scene refinement.
- One LLM call for storyboard generation.
- Five image generation calls.
- One image-processing operation.

## **Generation usage**

```
class GenerationUsage(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "generation_usage"    user_id: uuid.UUID = Field(        foreign_key="users.id",        index=True,    )    story_id: uuid.UUID = Field(        foreign_key="stories.id",        index=True,    )    job_id: uuid.UUID | None = Field(        default=None,        foreign_key="ai_jobs.id",        index=True,    )    provider: str    model_name: str    operation: str    input_tokens: int = Field(default=0)    output_tokens: int = Field(default=0)    image_count: int = Field(default=0)    estimated_cost: float = Field(default=0)    actual_cost: float = Field(default=0)    currency: str = Field(default="USD")
```

This allows you to eventually answer questions like:

- How much did it cost to generate this comic?
- Which model is most expensive?
- How much does a user spend on average?
- Which generation workflow is inefficient?
- How much did regenerating this panel cost?
- Which AI provider offers the best quality per dollar?

Since you're trying to build this economically, I consider this table important from the beginning.

# **15. Comic pages and exports**

You should have a distinction between the individual panels and the actual assembled comic pages.

A chapter may contain 25 panels but be rendered into 8 pages depending on layout.

## **Comic pages**

```
class ComicPage(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "comic_pages"    chapter_id: uuid.UUID = Field(        foreign_key="chapters.id",        index=True,    )    page_number: int    page_layout: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )    rendered_asset_id: uuid.UUID | None = Field(        default=None,        foreign_key="assets.id",    )    status: str = "draft"    revision_number: int = Field(default=1)
```

## **Comic exports**

```
class ComicExport(UUIDMixin, TimestampMixin, table=True):    __tablename__ = "comic_exports"    story_id: uuid.UUID = Field(        foreign_key="stories.id",        index=True,    )    user_id: uuid.UUID = Field(        foreign_key="users.id",        index=True,    )    format: ExportFormat    export_settings: dict = Field(        default_factory=dict,        sa_column=Column(JSONB, nullable=False),    )    status: JobStatus = Field(        default=JobStatus.QUEUED,        index=True,    )    asset_id: uuid.UUID | None = Field(        default=None,        foreign_key="assets.id",    )    error_message: str | None = None    completed_at: datetime | None = None
```

This allows the user to export:

- Entire story as PDF.
- Individual chapters as PDFs.
- CBZ for comic readers.
- Individual pages as images.
- Preview images for sharing.

# **16. Indexes and constraints**

Indexes are important because as StoryLua grows, users will have many stories, chapters, panels, assets and jobs.

I wouldn't indiscriminately index every column. Index fields that are commonly used for filtering, sorting, joins and lookup.

## **Indexes I'd add**

| Table                   | Index / constraint                 | Why                             |
| ----------------------- | ---------------------------------- | ------------------------------- |
| `users`                 | Unique email                       | Account lookup                  |
| `users`                 | Unique username                    | Profile lookup                  |
| `stories`               | `owner_id, updated_at DESC`        | User's recent projects          |
| `stories`               | `status, current_stage`            | Project filtering               |
| `story_collaborators`   | Unique `story_id, user_id`         | Prevent duplicate collaborators |
| `conversation_messages` | `conversation_id, sequence_number` | Load conversation in order      |
| `story_concepts`        | `story_id, version`                | Retrieve concept revisions      |
| `story_decisions`       | `story_id, decision_key, status`   | Retrieve approved decisions     |
| `characters`            | `story_id, status`                 | Load characters by project      |
| `character_references`  | `character_id, is_canonical`       | Load approved references        |
| `story_arcs`            | `story_id, sort_order`             | Load arcs in order              |
| `chapters`              | Unique `story_id, chapter_number`  | Chapter ordering                |
| `scenes`                | Unique `chapter_id, scene_number`  | Scene ordering                  |
| `storyboards`           | `scene_id, is_current`             | Load current storyboard         |
| `storyboard_panels`     | `storyboard_id, panel_number`      | Ordered storyboard              |
| `comic_panels`          | `scene_id, sort_order`             | Load comic panels               |
| `panel_dialogue`        | `panel_id, sequence_number`        | Load dialogue in order          |
| `assets`                | Unique `storage_key`               | Asset retrieval                 |
| `assets`                | `story_id, asset_type`             | Asset filtering                 |
| `ai_jobs`               | `status, created_at`               | Worker job retrieval            |
| `ai_jobs`               | Unique idempotency key             | Prevent duplicate jobs          |
| `generation_usage`      | `user_id, created_at`              | Cost analytics                  |
| `comic_pages`           | Unique `chapter_id, page_number`   | Page ordering                   |
| `comic_exports`         | `story_id, status`                 | Export retrieval                |

## **Composite index examples**

For Stories:

```
from sqlalchemy import Indexclass Story(...):    __table_args__ = (        Index(            "ix_stories_owner_updated",            "owner_id",            "updated_at",        ),    )
```

For chapters:

```
class Chapter(...):    __table_args__ = (        UniqueConstraint(            "story_id",            "chapter_number",            name="uq_story_chapter_number",        ),    )
```

For scenes:

```
class Scene(...):    __table_args__ = (        UniqueConstraint(            "chapter_id",            "scene_number",            name="uq_chapter_scene_number",        ),    )
```

For panel dialogue:

```
class PanelDialogue(...):    __table_args__ = (        UniqueConstraint(            "panel_id",            "sequence_number",            name="uq_panel_dialogue_sequence",        ),    )
```

For idempotent generation jobs:

```
class AIJob(...):    __table_args__ = (        UniqueConstraint(            "idempotency_key",            name="uq_ai_job_idempotency_key",        ),    )
```

I'd make the idempotency key nullable because not every operation necessarily needs one, but every generation operation that can be retried should ideally have one.

# **17. Database connection and session setup**

I'd use asynchronous PostgreSQL connections with SQLAlchemy/SQLModel.

This is a good fit for FastAPI because many requests are waiting on database queries, storage operations and external APIs.

## **Dependencies**

```
pip install sqlmodel sqlalchemy asyncpg alembic
```

## **Database configuration**

```
# app/db/session.pyimport osfrom sqlalchemy.ext.asyncio import (    create_async_engine,    async_sessionmaker,    AsyncSession,)DATABASE_URL = os.getenv("DATABASE_URL")engine = create_async_engine(    DATABASE_URL,    echo=False,    pool_size=10,    max_overflow=20,    pool_pre_ping=True,)AsyncSessionLocal = async_sessionmaker(    engine,    class_=AsyncSession,    expire_on_commit=False,)async def get_session():    async with AsyncSessionLocal() as session:        yield session
```

Your database URL should look like:

```
DATABASE_URL=postgresql+asyncpg://storylua_user:password@localhost:5432/storylua
```

For production, use environment variables or your deployment platform's secrets manager. Don't commit credentials.

## **FastAPI dependency**

```
# app/api/dependencies.pyfrom typing import Annotatedfrom fastapi import Dependsfrom sqlalchemy.ext.asyncio import AsyncSessionfrom app.db.session import get_sessionSessionDep = Annotated[    AsyncSession,    Depends(get_session),]
```

An endpoint can then use:

```
from fastapi import APIRouterrouter = APIRouter()@router.get("/stories")async def get_stories(    session: SessionDep,):    ...
```

# **18. How I'd handle migrations**

Don't use `create_all()` as your production schema management strategy.

Use **Alembic**.

```
alembic init -t async migrations
```

Configure Alembic to import all SQLModel models so the migration generator knows about the tables.

Then, whenever the schema changes:

```
alembic revision --autogenerate -m "create initial StoryLua schema"
```

Review the migration generated by Alembic.

Then apply it:

```
alembic upgrade head
```

When you need to undo a migration during development:

```
alembic downgrade -1
```

The migration system lets you evolve the database safely as StoryLua grows.

For example:

- Today, character profiles contain a JSONB `appearance`.
- Later, you add character outfits.
- Later, you add expressions and expression references.
- Later, you add character voice information.

You can introduce those changes incrementally without destroying existing projects.

# **19. The API endpoints this schema supports**

I'd design the API around the creative journey, not around raw database tables.

Here is the initial REST API structure I'd use.

## **Projects**

```
POST    /api/v1/stories
GET     /api/v1/stories
GET     /api/v1/stories/{story_id}
PATCH   /api/v1/stories/{story_id}
DELETE  /api/v1/stories/{story_id}
```

## **Guided discovery**

```
POST    /api/v1/stories/{story_id}/discovery/start
POST    /api/v1/stories/{story_id}/discovery/respond
GET     /api/v1/stories/{story_id}/discovery
```

## **Story concept**

```
POST    /api/v1/stories/{story_id}/concept/generate
GET     /api/v1/stories/{story_id}/concept
PATCH   /api/v1/stories/{story_id}/concept
POST    /api/v1/stories/{story_id}/concept/approve
```

## **Characters**

```
POST    /api/v1/stories/{story_id}/characters
GET     /api/v1/stories/{story_id}/characters
GET     /api/v1/characters/{character_id}
PATCH   /api/v1/characters/{character_id}
DELETE  /api/v1/characters/{character_id}

POST    /api/v1/characters/{character_id}/generate-image
POST    /api/v1/characters/{character_id}/references
POST    /api/v1/characters/{character_id}/approve
```

## **Worldbuilding**

```
GET     /api/v1/stories/{story_id}/world
PATCH   /api/v1/stories/{story_id}/world

POST    /api/v1/stories/{story_id}/world/locations
PATCH   /api/v1/locations/{location_id}
DELETE  /api/v1/locations/{location_id}

POST    /api/v1/stories/{story_id}/world/lore
PATCH   /api/v1/world-lore/{lore_id}
```

## **Plot**

```
POST    /api/v1/stories/{story_id}/outline/generate
GET     /api/v1/stories/{story_id}/outline
PATCH   /api/v1/stories/{story_id}/outline
POST    /api/v1/stories/{story_id}/outline/approve
```

## **Chapters and scenes**

```
POST    /api/v1/stories/{story_id}/chapters
GET     /api/v1/stories/{story_id}/chapters
PATCH   /api/v1/chapters/{chapter_id}
DELETE  /api/v1/chapters/{chapter_id}

POST    /api/v1/chapters/{chapter_id}/scenes/generate
POST    /api/v1/chapters/{chapter_id}/scenes
GET     /api/v1/chapters/{chapter_id}/scenes

GET     /api/v1/scenes/{scene_id}
PATCH   /api/v1/scenes/{scene_id}
POST    /api/v1/scenes/{scene_id}/approve
```

## **Storyboard and panels**

```
POST    /api/v1/scenes/{scene_id}/storyboard/generate
GET     /api/v1/scenes/{scene_id}/storyboard
PATCH   /api/v1/storyboards/{storyboard_id}
POST    /api/v1/storyboards/{storyboard_id}/approve

POST    /api/v1/scenes/{scene_id}/generate-panels
GET     /api/v1/scenes/{scene_id}/panels
GET     /api/v1/panels/{panel_id}
PATCH   /api/v1/panels/{panel_id}
POST    /api/v1/panels/{panel_id}/regenerate
POST    /api/v1/panels/{panel_id}/approve
```

## **Comic editor**

```
GET     /api/v1/chapters/{chapter_id}/pages
POST    /api/v1/chapters/{chapter_id}/pages
PATCH   /api/v1/pages/{page_id}
POST    /api/v1/pages/{page_id}/render

PATCH   /api/v1/panels/{panel_id}/dialogue
PATCH   /api/v1/panels/{panel_id}/layout
POST    /api/v1/panels/{panel_id}/revisions
```

## **Jobs and exports**

```
GET     /api/v1/jobs/{job_id}
GET     /api/v1/stories/{story_id}/jobs

POST    /api/v1/stories/{story_id}/exports
GET     /api/v1/stories/{story_id}/exports
GET     /api/v1/exports/{export_id}
```

You don't have to implement every endpoint immediately. This is the API roadmap supported by the database design.

# **20. Example: the complete data flow for a new comic**

Let's walk through what happens in the database when the user creates their first comic.

Cloudflare R2Redis/CeleryStory AIPostgreSQLFastAPIFlutterCloudflare R2Redis/CeleryStory AIPostgreSQLFastAPIFlutter#chatgpt-mermaid-\_r_2d1\_{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;fill:rgb(237, 237, 237);}@keyframes edge-animation-frame{from{stroke-dashoffset:0;}}@keyframes dash{to{stroke-dashoffset:0;}}#chatgpt-mermaid-\_r_2d1\_ .edge-animation-slow{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 50s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-\_r_2d1\_ .edge-animation-fast{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 20s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-\_r_2d1\_ .error-icon{fill:rgb(48, 48, 48);}#chatgpt-mermaid-\_r_2d1\_ .error-text{fill:rgb(237, 237, 237);stroke:rgb(237, 237, 237);}#chatgpt-mermaid-\_r_2d1\_ .edge-thickness-normal{stroke-width:1px;}#chatgpt-mermaid-\_r_2d1\_ .edge-thickness-thick{stroke-width:3.5px;}#chatgpt-mermaid-\_r_2d1\_ .edge-pattern-solid{stroke-dasharray:0;}#chatgpt-mermaid-\_r_2d1\_ .edge-thickness-invisible{stroke-width:0;fill:none;}#chatgpt-mermaid-\_r_2d1\_ .edge-pattern-dashed{stroke-dasharray:3;}#chatgpt-mermaid-\_r_2d1\_ .edge-pattern-dotted{stroke-dasharray:2;}#chatgpt-mermaid-\_r_2d1\_ .marker{fill:rgb(175, 175, 175);stroke:rgb(175, 175, 175);}#chatgpt-mermaid-\_r_2d1\_ .marker.cross{stroke:rgb(175, 175, 175);}#chatgpt-mermaid-\_r_2d1\_ svg{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;}#chatgpt-mermaid-\_r_2d1\_ p{margin:0;}#chatgpt-mermaid-\_r_2d1\_ .actor{stroke:rgb(31, 78, 148);fill:rgb(9, 23, 44);stroke-width:1;}#chatgpt-mermaid-\_r_2d1\_ rect.actor.outer-path[data-look="neo"]{filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_2d1\_ rect.note[data-look="neo"]{stroke:rgb(58, 132, 63);fill:rgb(48, 48, 48);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_2d1\_ text.actor>tspan{fill:rgb(237, 237, 237);stroke:none;}#chatgpt-mermaid-\_r_2d1\_ .actor-line{stroke:rgb(175, 175, 175);}#chatgpt-mermaid-\_r_2d1\_ .innerArc{stroke-width:1.5;stroke-dasharray:none;}#chatgpt-mermaid-\_r_2d1\_ .messageLine0{stroke-width:1.5;stroke-dasharray:none;stroke:rgb(154, 154, 154);}#chatgpt-mermaid-\_r_2d1\_ .messageLine1{stroke-width:1.5;stroke-dasharray:2,2;stroke:rgb(154, 154, 154);}#chatgpt-mermaid-\_r_2d1\_ [id$="-arrowhead"] path{fill:rgb(154, 154, 154);stroke:rgb(154, 154, 154);}#chatgpt-mermaid-\_r_2d1\_ .sequenceNumber{fill:rgb(0, 0, 0);}#chatgpt-mermaid-\_r_2d1\_ [id$="-sequencenumber"]{fill:rgb(154, 154, 154);}#chatgpt-mermaid-\_r_2d1\_ [id$="-crosshead"] path{fill:rgb(154, 154, 154);stroke:rgb(154, 154, 154);}#chatgpt-mermaid-\_r_2d1\_ .messageText{fill:rgb(237, 237, 237);stroke:none;}#chatgpt-mermaid-\_r_2d1\_ .labelBox{stroke:rgba(255, 255, 255, 0.15);fill:rgb(0, 0, 0);filter:none;}#chatgpt-mermaid-\_r_2d1\_ .labelText,#chatgpt-mermaid-\_r_2d1\_ .labelText>tspan{fill:rgb(237, 237, 237);stroke:none;}#chatgpt-mermaid-\_r_2d1\_ .loopText,#chatgpt-mermaid-\_r_2d1\_ .loopText>tspan{fill:rgb(237, 237, 237);stroke:none;}#chatgpt-mermaid-\_r_2d1\_ .sectionTitle,#chatgpt-mermaid-\_r_2d1\_ .sectionTitle>tspan{fill:rgb(237, 237, 237);stroke:none;}#chatgpt-mermaid-\_r_2d1\_ .loopLine{stroke-width:2px;stroke-dasharray:2,2;stroke:rgba(255, 255, 255, 0.15);fill:rgba(255, 255, 255, 0.15);}#chatgpt-mermaid-\_r_2d1\_ .note{stroke:rgb(58, 132, 63);fill:rgb(48, 48, 48);}#chatgpt-mermaid-\_r_2d1\_ .noteText,#chatgpt-mermaid-\_r_2d1\_ .noteText>tspan{fill:rgb(237, 237, 237);stroke:none;font-weight:normal;}#chatgpt-mermaid-\_r_2d1\_ .activation0{fill:rgb(48, 48, 48);stroke:hsl(0, 0%, 8.8235294118%);}#chatgpt-mermaid-\_r_2d1\_ .activation1{fill:rgb(48, 48, 48);stroke:hsl(0, 0%, 8.8235294118%);}#chatgpt-mermaid-\_r_2d1\_ .activation2{fill:rgb(48, 48, 48);stroke:hsl(0, 0%, 8.8235294118%);}#chatgpt-mermaid-\_r_2d1\_ .actorPopupMenu{position:absolute;}#chatgpt-mermaid-\_r_2d1\_ .actorPopupMenuPanel{position:absolute;fill:rgb(9, 23, 44);box-shadow:0px 8px 16px 0px rgba(0,0,0,0.2);filter:drop-shadow(3px 5px 2px rgb(0 0 0 / 0.4));}#chatgpt-mermaid-\_r_2d1\_ .actor-man circle,#chatgpt-mermaid-\_r_2d1\_ line{fill:rgb(9, 23, 44);stroke-width:2px;}#chatgpt-mermaid-\_r_2d1\_ g rect.rect{filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));stroke:rgb(31, 78, 148);}#chatgpt-mermaid-\_r_2d1\_ .node .neo-node{stroke:rgb(31, 78, 148);}#chatgpt-mermaid-\_r_2d1\_ [data-look="neo"].node rect,#chatgpt-mermaid-\_r_2d1\_ [data-look="neo"].cluster rect,#chatgpt-mermaid-\_r_2d1\_ [data-look="neo"].node polygon{stroke:url(#chatgpt-mermaid-\_r_2d1\_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_2d1\_ [data-look="neo"].swimlane.cluster rect{filter:none;}#chatgpt-mermaid-\_r_2d1\_ [data-look="neo"].node path{stroke:url(#chatgpt-mermaid-\_r_2d1\_-gradient);stroke-width:1px;}#chatgpt-mermaid-\_r_2d1\_ [data-look="neo"].node .outer-path{filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_2d1\_ [data-look="neo"].node .neo-line path{stroke:rgb(31, 78, 148);filter:none;}#chatgpt-mermaid-\_r_2d1\_ [data-look="neo"].node circle{stroke:url(#chatgpt-mermaid-\_r_2d1\_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_2d1\_ [data-look="neo"].node circle .state-start{fill:#000000;}#chatgpt-mermaid-\_r_2d1\_ [data-look="neo"].icon-shape .icon{fill:url(#chatgpt-mermaid-\_r_2d1\_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_2d1\_ [data-look="neo"].icon-shape .icon-neo path{stroke:url(#chatgpt-mermaid-\_r_2d1\_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_2d1\_ :root{--mermaid-font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";}User"A boy whose shadow is alive"POST /storiesCreate StoryStory IDStory createdStart discoveryCreate ConversationGenerate discovery questionStructured questionSave messageShow questionAnswers questionSubmit responseSave user responseContinue discoveryNext question / conceptSave conceptApprove conceptUpdate approval statusCharacter image jobGenerate characterGenerated imageUpload imageSave asset + referenceSave approved charactersGenerate outlineStructured outlineSave chapters & scenesGenerate storyboardPanel specificationsSave storyboardGenerate panel imagesGenerate imagesImagesUpload imagesUpdate panel + assetsLoad comicFetch panels + assetsComic contentDisplay finished comicUser

This architecture makes it possible for the user to close the app while generation is running. The work is not tied to the mobile session.

# **21. Important design decisions before implementing**

There are a few things I would deliberately get right from the start.

### **Keep story data separate from AI chat history**

The conversation helps develop the story, but approved content should live in structured entities.

Don't make the AI reread 400 messages every time you generate a panel.

Instead, assemble relevant context from:

- Approved story concept.
- Approved character profiles.
- Relevant world lore.
- Chapter synopsis.
- Scene content.
- Approved storyboard.
- Relevant previous panels.

This will reduce context costs and improve consistency.

### **Don't store AI-generated content without validation**

The AI should return structured JSON, and your backend should validate it with Pydantic schemas before writing it to the database.

For example, when generating a storyboard, validate:

- Panel count is within the allowed range.
- Panel descriptions are not empty.
- Character IDs refer to characters belonging to the current story.
- Dialogue characters exist.
- Panel ordering is valid.
- Required scene information exists.

If validation fails, attempt a controlled repair or retry rather than blindly inserting invalid data.

### **Use approvals as gates**

The AI can suggest a character, plot or storyboard, but the user should approve important creative decisions.

I'd treat these stages as approval gates:

- Story concept.
- Main character designs.
- Plot outline.
- Chapter scenes.
- Storyboard.

You can optionally offer an auto-approve mode for users who want faster creation, but the default should be guided.

### **Use soft deletion for projects**

Instead of immediately deleting a story, set `deleted_at`.

That allows accidental deletion recovery and gives you a window for cleanup of associated assets and generated files.

### **Version AI-generated outputs**

When the user regenerates something, don't overwrite the previous output.

Preserve the previous revision, record the new generation and allow the user to revert.

### **Use database transactions**

For multi-step operations, such as approving a concept and updating the current story stage, use transactions so the database doesn't end up partially updated.

### **Validate ownership on every request**

Every story, character, scene, panel, asset and export access must be checked against the authenticated user and the story's permissions.

Never trust a UUID supplied by the Flutter client as proof of ownership.

# **22. My recommended implementation order**

Don't create all these tables in one day. I'd build and migrate them in logical groups.

## **StoryLua database implementation checklist**

Build the foundation before the AI production pipeline.

**Foundation**

Users

Stories

Collaborators

Story versions

Database session

Alembic

**Guided storytelling**

Conversations

Messages

Story concepts

Story decisions

**Story development**

Characters

Character references

Relationships

Worlds

Locations

Lore

Story arcs

**Narrative production**

Chapters

Scenes

Storyboards

Storyboard panels

**Comic production**

Comic panels

Dialogue

Assets

Panel asset versions

Comic pages

**AI infrastructure**

AI jobs

Generation usage

Job retries

Idempotency

Generation status tracking

**Export**

Comic exports

PDF renderer

CBZ support

Export history

0 of 35 completed

## **What I would build first**

For the first database migration, I would only create:

- `users`
- `stories`
- `story_conversations`
- `conversation_messages`
- `story_concepts`
- `story_decisions`
- `story_versions`

That is enough to build the first genuinely useful StoryLua feature: **a user enters a vague idea, and StoryLua guides them through developing it into a compelling story concept.**

Then we build character development on top of it, followed by the rest of the pipeline.

One technical note: the model snippets above are a design blueprint, not yet a single copy-paste-ready module. Before implementation, I'd consolidate the shared mixins, enum mappings, UUID foreign keys, constraints, relationships, indexes and Pydantic validation into a coherent working codebase.

My recommendation for our next step is to turn this design into a **real FastAPI + SQLModel project foundation with all initial models, Alembic setup, PostgreSQL Docker configuration and the first migration**, so you can actually run it locally and start building StoryLua against it.  Generate StoryLua backend foundation