"""REST endpoints for guided Discovery, Concepts, and Decisions."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from sqlmodel import select

from app.core.deps import ActorDep, SessionDep, get_owned_story
from app.core.models.base import utc_now
from app.core.models.discovery import (
    ConversationMessage,
    StoryConcept,
    StoryConversation,
    StoryDecision,
)
from app.core.models.enums import ApprovalStatus, ConversationRole, MessageType
from app.features.discovery.schemas import (
    ConceptRead,
    ConceptUpdate,
    ConversationMessageRead,
    ConversationRead,
    DecisionRead,
    DiscoveryRespondRequest,
)

router = APIRouter(prefix="/stories/{story_id}", tags=["discovery"])


@router.post(
    "/discovery/start",
    response_model=ConversationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Start guided story discovery",
)
async def api_start_discovery(
    story_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> ConversationRead:
    story = await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    conv = StoryConversation(
        story_id=story.id,
        conversation_type="discovery",
        title="Story Discovery",
    )
    session.add(conv)
    await session.commit()
    await session.refresh(conv)

    msg = ConversationMessage(
        conversation_id=conv.id,
        role=ConversationRole.USER,
        content=story.initial_idea,
        message_type=MessageType.TEXT,
        sequence_number=1,
    )
    session.add(msg)
    await session.commit()
    await session.refresh(msg)

    return ConversationRead(
        id=conv.id,
        story_id=conv.story_id,
        conversation_type=conv.conversation_type,
        title=conv.title,
        is_active=conv.is_active,
        messages=[ConversationMessageRead.model_validate(msg)],
        created_at=conv.created_at,
    )


@router.post(
    "/discovery/respond",
    response_model=ConversationMessageRead,
    status_code=status.HTTP_201_CREATED,
    summary="Send a response in the discovery conversation",
)
async def api_respond_discovery(
    story_id: UUID,
    payload: DiscoveryRespondRequest,
    actor: ActorDep,
    session: SessionDep,
) -> ConversationMessageRead:
    await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    conv_result = await session.exec(
        select(StoryConversation)
        .where(
            StoryConversation.story_id == story_id,
            StoryConversation.conversation_type == "discovery",
            StoryConversation.is_active.is_(True),  # type: ignore[union-attr]
        )
        .order_by(StoryConversation.created_at.desc())  # type: ignore[union-attr]
        .limit(1)
    )
    conv = conv_result.first()
    if conv is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active discovery conversation found. Start discovery first.",
        )

    msgs_result = await session.exec(
        select(ConversationMessage)
        .where(ConversationMessage.conversation_id == conv.id)
        .order_by(ConversationMessage.sequence_number)
    )
    messages = list(msgs_result.all())
    next_seq = (messages[-1].sequence_number + 1) if messages else 1

    msg = ConversationMessage(
        conversation_id=conv.id,
        role=ConversationRole.USER,
        content=payload.content,
        message_type=MessageType.TEXT,
        structured_data=payload.structured_data,
        sequence_number=next_seq,
    )
    session.add(msg)
    await session.commit()
    await session.refresh(msg)
    return ConversationMessageRead.model_validate(msg)


@router.get(
    "/discovery",
    response_model=ConversationRead,
    summary="Get current discovery conversation",
)
async def api_get_discovery(
    story_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> ConversationRead:
    await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    conv_result = await session.exec(
        select(StoryConversation)
        .where(
            StoryConversation.story_id == story_id,
            StoryConversation.conversation_type == "discovery",
            StoryConversation.is_active.is_(True),  # type: ignore[union-attr]
        )
        .order_by(StoryConversation.created_at.desc())  # type: ignore[union-attr]
        .limit(1)
    )
    conv = conv_result.first()
    if conv is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No discovery conversation found for this story.",
        )

    msgs_result = await session.exec(
        select(ConversationMessage)
        .where(ConversationMessage.conversation_id == conv.id)
        .order_by(ConversationMessage.sequence_number)
    )
    return ConversationRead(
        id=conv.id,
        story_id=conv.story_id,
        conversation_type=conv.conversation_type,
        title=conv.title,
        is_active=conv.is_active,
        messages=[ConversationMessageRead.model_validate(m) for m in msgs_result.all()],
        created_at=conv.created_at,
    )


@router.get(
    "/concept",
    response_model=ConceptRead,
    summary="Get the current story concept",
)
async def api_get_concept(
    story_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> ConceptRead:
    await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    result = await session.exec(
        select(StoryConcept)
        .where(
            StoryConcept.story_id == story_id,
            StoryConcept.is_current.is_(True),  # type: ignore[union-attr]
        )
        .order_by(StoryConcept.version.desc())  # type: ignore[union-attr]
        .limit(1)
    )
    concept = result.first()
    if concept is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No concept found for this story. Generate one first.",
        )
    return ConceptRead.model_validate(concept)


@router.patch(
    "/concept",
    response_model=ConceptRead,
    summary="Update the current story concept",
)
async def api_update_concept(
    story_id: UUID,
    payload: ConceptUpdate,
    actor: ActorDep,
    session: SessionDep,
) -> ConceptRead:
    await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    result = await session.exec(
        select(StoryConcept)
        .where(
            StoryConcept.story_id == story_id,
            StoryConcept.is_current.is_(True),  # type: ignore[union-attr]
        )
        .order_by(StoryConcept.version.desc())  # type: ignore[union-attr]
        .limit(1)
    )
    concept = result.first()
    if concept is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No concept found for this story. Generate one first.",
        )
    for key, value in payload.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(concept, key, value)
    session.add(concept)
    await session.commit()
    await session.refresh(concept)
    return ConceptRead.model_validate(concept)


@router.post(
    "/concept/approve",
    response_model=ConceptRead,
    summary="Approve the current story concept",
)
async def api_approve_concept(
    story_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> ConceptRead:
    await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    result = await session.exec(
        select(StoryConcept)
        .where(
            StoryConcept.story_id == story_id,
            StoryConcept.is_current.is_(True),  # type: ignore[union-attr]
        )
        .order_by(StoryConcept.version.desc())  # type: ignore[union-attr]
        .limit(1)
    )
    concept = result.first()
    if concept is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No concept found for this story. Generate one first.",
        )
    concept.approval_status = ApprovalStatus.APPROVED
    concept.approved_at = utc_now()
    session.add(concept)
    await session.commit()
    await session.refresh(concept)
    return ConceptRead.model_validate(concept)


@router.get(
    "/decisions",
    response_model=list[DecisionRead],
    summary="List all creative decisions for a story",
)
async def api_list_decisions(
    story_id: UUID,
    actor: ActorDep,
    session: SessionDep,
) -> list[DecisionRead]:
    await get_owned_story(session, story_id, actor.owner_id)  # type: ignore[arg-type]
    result = await session.exec(
        select(StoryDecision)
        .where(StoryDecision.story_id == story_id)
        .order_by(StoryDecision.created_at)
    )
    return [DecisionRead.model_validate(d) for d in result.all()]

