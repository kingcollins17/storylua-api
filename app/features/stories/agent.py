"""AI story assistant orchestrating guided/advanced conversations with DB tool calls."""

from __future__ import annotations

import json
import re
from typing import Any
from uuid import UUID

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from pydantic import ValidationError
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.models.discovery import ConversationMessage, StoryConversation
from app.core.models.enums import ConversationRole, CreationMode, JobStatus, JobType, MessageType
from app.core.models.story import Story
from app.core.services.llm import LLMService
from app.features.stories.compression import build_compressed_story_context
from app.features.stories.schemas import QueuedJobRead, StoryChatResponse, StoryFull
from app.features.stories.service import load_story_full
from app.features.stories.tools import build_story_tools

MAX_TOOL_ITERATIONS = 8
MAX_MESSAGES = 25
_SUGGESTED_ACTIONS_RE = re.compile(
    r"<suggested_actions>\s*(.*?)\s*</suggested_actions>",
    re.DOTALL | re.IGNORECASE,
)


def _build_system_prompt(mode: CreationMode, compressed_context: str) -> str:
    """Build mode-specific instructions and compressed story context."""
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

    return (
        f"{mode_instructions}\n\n"
        "Always persist any story changes using the provided tools before replying.\n"
        "Whenever you create or update any story part via a tool, include an ultra-compressed "
        "1-line summary (<= 200 chars, key facts/names/visuals only) in the tool's `compressed_summary` argument "
        "so the compressed story state stays in sync.\n"
        "At the very end of your final response, include a JSON array of 2 to 4 concise, "
        "actionable next-step suggestions for the user wrapped in <suggested_actions>...</suggested_actions> "
        "tags, based on the current conversation and story state "
        '(for example: <suggested_actions>["Create the main antagonist", '
        '"Flesh out the setting", "Outline Chapter 1"]</suggested_actions>).\n\n'
        f"Compressed Story State:\n{compressed_context}"
    )


def _extract_suggested_actions(text: str) -> tuple[str, list[str]]:
    """Extract and strip <suggested_actions> JSON array from the assistant reply."""
    match = _SUGGESTED_ACTIONS_RE.search(text)
    if match is None:
        return text, []

    cleaned_reply = _SUGGESTED_ACTIONS_RE.sub("", text).strip()
    raw_block = match.group(1).strip()
    try:
        parsed = json.loads(raw_block)
    except ValueError:
        return cleaned_reply, []

    if not isinstance(parsed, list):
        return cleaned_reply, []

    actions = [str(item).strip() for item in parsed if isinstance(item, str) and item.strip()]
    return cleaned_reply, actions[:5]


def _fallback_suggested_actions(story: StoryFull, mode: CreationMode) -> list[str]:
    """Build context-aware next-action suggestions from the current story state."""
    suggestions: list[str] = []
    if story.concept is None:
        suggestions.append("Define the story concept, tone, and art style")
    if not story.characters:
        suggestions.append("Create the main protagonist and supporting characters")
    else:
        char_without_ref = next((c for c in story.characters if not c.references), None)
        if char_without_ref is not None:
            suggestions.append(f"Generate a visual reference image for {char_without_ref.name}")
    if story.world is None:
        suggestions.append("Build the story world and key locations")
    if not story.chapters:
        suggestions.append("Outline Chapter 1 and its opening scenes")
    else:
        unrendered_scene = next(
            (
                (ch.chapter_number, sc.scene_number)
                for ch in story.chapters
                for sc in ch.scenes
                if sc.page is not None and sc.page.panels and not sc.page.rendered_asset_id
            ),
            None,
        )
        if unrendered_scene is not None:
            ch_num, sc_num = unrendered_scene
            suggestions.append(f"Render the comic page for Chapter {ch_num}, Scene {sc_num}")
        else:
            suggestions.append("Draft the next scene and its comic panels")

    if mode == CreationMode.GUIDED and len(suggestions) < 3:
        suggestions.append("Refine character relationships and story conflicts")
    elif len(suggestions) < 3:
        suggestions.append("Expand the next chapter with detailed panel descriptions")

    return suggestions[:4]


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

    # Load up to MAX_MESSAGES most recent prior messages (chronological order)
    msgs_res = await session.exec(
        select(ConversationMessage)
        .where(ConversationMessage.conversation_id == conv.id)
        .order_by(ConversationMessage.sequence_number.desc())  # type: ignore[attr-defined]
        .limit(MAX_MESSAGES)
    )
    prior_messages = sorted(msgs_res.all(), key=lambda m: m.sequence_number)[-MAX_MESSAGES:]
    next_seq = (prior_messages[-1].sequence_number + 1) if prior_messages else 1

    # Load ultra-compressed story context instead of the full story tree
    compressed_context = await build_compressed_story_context(session, story)
    system_prompt = _build_system_prompt(active_mode, compressed_context)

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
    queued_jobs: list[QueuedJobRead] = []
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
                try:
                    tool_output = str(await tool_fn.ainvoke(tool_args))
                except ValidationError as exc:
                    tool_output = f"Error: invalid arguments for tool '{tool_name}': {exc}"
                try:
                    parsed_output = json.loads(tool_output)
                except ValueError:
                    parsed_output = None
                if (
                    isinstance(parsed_output, dict)
                    and parsed_output.get("queued") is True
                    and parsed_output.get("job_id")
                ):
                    try:
                        job_type_raw = parsed_output.get("job_type") or (
                            JobType.CHARACTER_IMAGE.value
                            if tool_name == "generate_character_reference"
                            else JobType.COMIC_RENDER.value
                        )
                        queued_jobs.append(
                            QueuedJobRead(
                                job_id=UUID(str(parsed_output["job_id"])),
                                job_type=JobType(str(job_type_raw)),
                                status=JobStatus.QUEUED,
                            )
                        )
                    except (ValueError, TypeError):
                        pass

            lc_messages.append(ToolMessage(content=tool_output, tool_call_id=tool_id))

    raw_reply = _extract_reply_text(ai_reply_msg) if ai_reply_msg is not None else ""
    reply_text, suggested_actions = _extract_suggested_actions(raw_reply)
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
    session.add(user_msg_row)
    await session.flush()

    await session.refresh(story)
    updated_story = await load_story_full(session, story)
    if not suggested_actions:
        suggested_actions = _fallback_suggested_actions(updated_story, active_mode)

    structured_data: dict[str, Any] = {"suggested_actions": suggested_actions}
    if tool_calls_made:
        structured_data["tool_calls"] = tool_calls_made
    if queued_jobs:
        structured_data["jobs"] = [
            {
                "job_id": str(j.job_id),
                "job_type": j.job_type.value,
                "status": j.status.value,
            }
            for j in queued_jobs
        ]

    ai_msg_row = ConversationMessage(
        conversation_id=conv.id,
        role=ConversationRole.ASSISTANT,
        message_type=MessageType.TEXT,
        content=reply_text,
        structured_data=structured_data,
        sequence_number=next_seq + 1,
    )
    session.add(ai_msg_row)
    await session.commit()

    return StoryChatResponse(
        reply=reply_text,
        mode=active_mode,
        tool_calls_made=tool_calls_made,
        jobs=queued_jobs,
        suggested_actions=suggested_actions,
        story=updated_story,
    )

