"""Unit tests for story AI tools and agent validation error recovery."""

from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from langchain_core.messages import AIMessage, ToolMessage

from app.core.models.base import utc_now
from app.core.models.enums import CreationMode, CreationStage, StoryStatus, Visibility
from app.core.models.story import Story
from app.features.stories.agent import run_story_ai_chat
from app.features.stories.schemas import StoryFull
from app.features.stories.tools import build_story_tools


def _make_mock_session() -> MagicMock:
    session = MagicMock()
    exec_result = MagicMock()
    exec_result.first.return_value = None
    exec_result.all.return_value = []
    session.exec = AsyncMock(return_value=exec_result)
    session.flush = AsyncMock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    session.add = MagicMock()
    return session


def test_target_audience_accepts_list_and_string() -> None:
    session = _make_mock_session()
    story = Story(id=uuid4(), title="Scandalous", user_id=uuid4())
    tools = {t.name: t for t in build_story_tools(session, story)}

    concept_raw = asyncio.run(
        tools["upsert_story_concept"].ainvoke(
            {
                "premise": "A marriage scandal triggered by a reckless affair.",
                "genre": ["Drama", "Romance"],
                "target_audience": ["Adults", "Young Adults"],
            }
        )
    )
    concept_out = json.loads(concept_raw)
    assert concept_out["updated"] == "concept"
    added_concept = session.add.call_args_list[0].args[0]
    assert added_concept.target_audience == "Adults, Young Adults"

    details_raw = asyncio.run(
        tools["update_story_details"].ainvoke(
            {
                "target_audience": ["Adults", "New Adult"],
            }
        )
    )
    details_out = json.loads(details_raw)
    assert details_out["updated"] == "story"
    assert story.target_audience == "Adults, New Adult"


def test_agent_recovers_from_tool_validation_error() -> None:
    session = _make_mock_session()
    story = Story(id=uuid4(), title="Scandalous", user_id=uuid4())

    first_ai = AIMessage(
        content="",
        tool_calls=[
            {
                "id": "call_1",
                "name": "upsert_story_concept",
                # Missing required `premise` triggers Pydantic ValidationError
                "args": {"logline": "A reckless affair"},
            }
        ],
    )
    second_ai = AIMessage(content="Let's refine your premise first.")

    llm_bound = MagicMock()
    llm_bound.ainvoke = AsyncMock(side_effect=[first_ai, second_ai])
    llm_service = MagicMock()
    llm_service.bind_tools.return_value = llm_bound

    now = utc_now()
    fake_story_full = StoryFull(
        id=story.id,
        owner_id=uuid4(),
        title=story.title,
        initial_idea="A marriage scandal",
        genre=[],
        tone=[],
        themes=[],
        creation_mode=CreationMode.GUIDED,
        status=StoryStatus.DRAFT,
        current_stage=CreationStage.CONCEPT,
        visibility=Visibility.PRIVATE,
        story_settings={},
        created_at=now,
        updated_at=now,
    )

    with (
        patch("app.features.stories.agent.build_compressed_story_context", AsyncMock(return_value="Story: Scandalous")),
        patch("app.features.stories.agent.load_story_full", AsyncMock(return_value=fake_story_full)),
    ):
        resp = asyncio.run(
            run_story_ai_chat(
                session=session,
                llm_service=llm_service,
                story=story,
                user_message="Let's start building my comic",
                mode=CreationMode.GUIDED,
            )
        )

    assert resp.reply == "Let's refine your premise first."
    assert llm_bound.ainvoke.await_count == 2
    second_call_messages = llm_bound.ainvoke.await_args_list[1].args[0]
    tool_msgs = [m for m in second_call_messages if isinstance(m, ToolMessage)]
    assert len(tool_msgs) == 1
    assert "Error: invalid arguments for tool 'upsert_story_concept'" in tool_msgs[0].content
