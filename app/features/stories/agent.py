"""AI story assistant orchestrating guided/advanced conversations with DB tool calls."""

from __future__ import annotations

from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.models.discovery import ConversationMessage, StoryConversation
from app.core.models.enums import ConversationRole, CreationMode, MessageType
from app.core.models.story import Story
from app.core.services.llm import LLMService
from app.features.stories.schemas import StoryChatResponse, StoryFull
from app.features.stories.service import load_story_full
from app.features.stories.tools import build_story_tools

MAX_TOOL_ITERATIONS = 8


def _build_system_prompt(mode: CreationMode, story_snapshot: StoryFull) -> str:
    """Build mode-specific instructions and current story context."""
    if mode == CreationMode.GUIDED:
        mode_instructions = (
            "You are StoryLua AI in GUIDED mode. Collaboratively guide the user step-by-step "
            "from their initial idea through concept, characters, worldbuilding, outline, chapters, and scenes. "
            "Ask focused, helpful questions when details are open-ended, and whenever the user states a preference "
            "or asks for a change, immediately use your database tools to update the story and its sub-parts."
        )
    else:
        mode_instructions = (
            "You are StoryLua AI in ADVANCED mode. The user prefers direct, fast creative execution. "
            "Proactively use your database tools to create and update the story metadata, concept, characters, "
            "worldbuilding, arcs, chapters, and scenes directly from the user's instructions without unnecessary "
            "hand-holding, then concisely summarize what you updated."
        )

    snapshot_json = story_snapshot.model_dump_json()
    return (
        f"{mode_instructions}\n\n"
        "Always persist any story changes using the provided tools before replying.\n\n"
        f"Current Story State (JSON):\n{snapshot_json}"
    )


def _extract_reply_text(message: BaseMessage) -> str:
    """Extract plain text content from an AIMessage."""
    content = message.content
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text", "")))
        return "\n".join(p for p in parts if p).strip()
    return str(content).strip()


async def run_story_ai_chat(
    session: AsyncSession,
    llm_service: LLMService,
    story: Story,
    user_message: str,
    mode: CreationMode | None = None,
) -> StoryChatResponse:
    """Run one turn of the AI story assistant, executing DB tool calls and returning StoryFull."""
    active_mode = mode or story.creation_mode
    if mode is not None and mode != story.creation_mode:
        story.creation_mode = mode
        session.add(story)

    # Ensure an active conversation exists for this story
    conv_res = await session.exec(
        select(StoryConversation)
        .where(
            StoryConversation.story_id == story.id,
            StoryConversation.is_active.is_(True),  # type: ignore[union-attr]
        )
        .order_by(StoryConversation.created_at.desc())  # type: ignore[union-attr]
        .limit(1)
    )
    conv = conv_res.first()
    if conv is None:
        conv = StoryConversation(
            story_id=story.id,
            conversation_type="story_ai",
            title=story.title,
        )
        session.add(conv)
        await session.flush()

    # Load prior messages
    msgs_res = await session.exec(
        select(ConversationMessage)
        .where(ConversationMessage.conversation_id == conv.id)
        .order_by(ConversationMessage.sequence_number)
    )
    prior_messages = list(msgs_res.all())
    next_seq = (prior_messages[-1].sequence_number + 1) if prior_messages else 1

    # Load current full story snapshot for system context
    snapshot = await load_story_full(session, story)
    system_prompt = _build_system_prompt(active_mode, snapshot)

    lc_messages: list[BaseMessage] = [SystemMessage(content=system_prompt)]
    for msg in prior_messages:
        if msg.role == ConversationRole.USER:
            lc_messages.append(HumanMessage(content=msg.content))
        elif msg.role == ConversationRole.ASSISTANT:
            lc_messages.append(AIMessage(content=msg.content))
    lc_messages.append(HumanMessage(content=user_message))

    tools = build_story_tools(session, story)
    tools_by_name = {t.name: t for t in tools}
    llm_with_tools = llm_service.bind_tools(tools)

    tool_calls_made: list[str] = []
    ai_reply_msg: BaseMessage | None = None

    for _ in range(MAX_TOOL_ITERATIONS):
        response = await llm_with_tools.ainvoke(lc_messages)
        lc_messages.append(response)
        ai_reply_msg = response

        tool_calls: list[dict[str, Any]] = getattr(response, "tool_calls", None) or []
        if not tool_calls:
            break

        for tc in tool_calls:
            tool_name = tc["name"]
            tool_args = tc.get("args", {})
            tool_id = tc.get("id", tool_name)
            tool_calls_made.append(tool_name)

            tool_fn = tools_by_name.get(tool_name)
            if tool_fn is None:
                tool_output = f"Error: unknown tool '{tool_name}'"
            else:
                tool_output = str(await tool_fn.ainvoke(tool_args))

            lc_messages.append(ToolMessage(content=tool_output, tool_call_id=tool_id))

    reply_text = _extract_reply_text(ai_reply_msg) if ai_reply_msg is not None else ""
    if not reply_text:
        reply_text = "Updated your story."

    # Persist user and assistant messages
    user_msg_row = ConversationMessage(
        conversation_id=conv.id,
        role=ConversationRole.USER,
        message_type=MessageType.TEXT,
        content=user_message,
        sequence_number=next_seq,
    )
    ai_msg_row = ConversationMessage(
        conversation_id=conv.id,
        role=ConversationRole.ASSISTANT,
        message_type=MessageType.TEXT,
        content=reply_text,
        structured_data={"tool_calls": tool_calls_made} if tool_calls_made else None,
        sequence_number=next_seq + 1,
    )
    session.add(user_msg_row)
    session.add(ai_msg_row)
    await session.commit()
    await session.refresh(story)

    updated_story = await load_story_full(session, story)
    return StoryChatResponse(
        reply=reply_text,
        mode=active_mode,
        tool_calls_made=tool_calls_made,
        story=updated_story,
    )

