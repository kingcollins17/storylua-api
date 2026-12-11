"""Unit tests for ImageGenService and StorageService."""

from __future__ import annotations

import asyncio
import base64
import io
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from PIL import Image

from pydantic import BaseModel

from app.core.config import Settings
from app.core.services import (
    ImageGenError,
    ImageGenService,
    LLMError,
    LLMService,
    StorageError,
    StorageService,
)


def _cf_settings(**overrides: object) -> Settings:
    defaults = {
        "cloudflare_account_id": "acc-123",
        "cloudflare_api_token": "tok-456",
        "cloudflare_image_model": "@cf/black-forest-labs/flux-2-dev",
        "r2_access_key_id": "r2-key",
        "r2_secret_access_key": "r2-secret",
        "r2_bucket_name": "storylua-test",
        "r2_public_base_url": "https://pub-test.r2.dev/",
    }
    defaults.update(overrides)
    return Settings(**defaults)  # type: ignore[arg-type]


def test_image_gen_validation_and_missing_creds() -> None:
    svc_no_creds = ImageGenService(_cf_settings(cloudflare_account_id="", cloudflare_api_token=""))
    with pytest.raises(ImageGenError, match="not configured"):
        asyncio.run(svc_no_creds.generate_image("a shadow boy"))

    svc = ImageGenService(_cf_settings())
    with pytest.raises(ValueError, match="Prompt must not be empty"):
        asyncio.run(svc.generate_image("   "))
    with pytest.raises(ValueError, match="steps must be between"):
        asyncio.run(svc.generate_image("a shadow boy", steps=9))
    with pytest.raises(ValueError, match="At most 4 reference images"):
        asyncio.run(svc.generate_image("a shadow boy", reference_images=[b"a"] * 5))
    with pytest.raises(ValueError, match="must not be empty"):
        asyncio.run(svc.generate_image("a shadow boy", reference_images=[b""]))


def _make_test_image(width: int, height: int, fmt: str = "JPEG") -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color=(12, 34, 56)).save(buf, format=fmt)
    return buf.getvalue()


def test_image_gen_success_base64_and_bytes() -> None:
    raw_bytes = _make_test_image(512, 512, "JPEG")
    b64 = base64.b64encode(raw_bytes).decode()

    json_resp = MagicMock()
    json_resp.status_code = 200
    json_resp.headers = {"content-type": "application/json"}
    json_resp.json.return_value = {"success": True, "result": {"image": b64}}

    mock_client = MagicMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)
    mock_client.post = AsyncMock(return_value=json_resp)

    svc = ImageGenService(_cf_settings())
    ref_png = _make_test_image(512, 512, "PNG")
    with patch("app.core.services.image_gen.httpx.AsyncClient", return_value=mock_client):
        result = asyncio.run(
            svc.generate_image("a cyberpunk lizard", steps=4, reference_images=[ref_png])
        )

    assert result.data == raw_bytes
    assert result.content_type == "image/jpeg"
    assert result.model == "@cf/black-forest-labs/flux-2-dev"
    mock_client.post.assert_awaited_once_with(
        "https://api.cloudflare.com/client/v4/accounts/acc-123/ai/run/@cf/black-forest-labs/flux-2-dev",
        headers={"Authorization": "Bearer tok-456"},
        files={
            "prompt": (None, "a cyberpunk lizard"),
            "width": (None, "512"),
            "height": (None, "512"),
            "steps": (None, "4"),
            "input_image_0": ("ref_0.png", ref_png, "image/png"),
        },
    )

    # Swagger UI placeholder "string" falls back to configured default; bare "flux-2-dev" gets prefixed
    mock_client.post = AsyncMock(return_value=json_resp)
    with patch("app.core.services.image_gen.httpx.AsyncClient", return_value=mock_client):
        res_placeholder = asyncio.run(svc.generate_image("a cyberpunk lizard", model="string"))
    assert res_placeholder.model == "@cf/black-forest-labs/flux-2-dev"

    mock_client.post = AsyncMock(return_value=json_resp)
    with patch("app.core.services.image_gen.httpx.AsyncClient", return_value=mock_client):
        res_short = asyncio.run(svc.generate_image("a cyberpunk lizard", model="flux-2-dev"))
    assert res_short.model == "@cf/black-forest-labs/flux-2-dev"

    # Also verify Klein model omits steps while enforcing 512x512
    mock_client.post = AsyncMock(return_value=json_resp)
    with patch("app.core.services.image_gen.httpx.AsyncClient", return_value=mock_client):
        asyncio.run(
            svc.generate_image("a cyberpunk lizard", model="@cf/black-forest-labs/flux-2-klein-4b")
        )
    mock_client.post.assert_awaited_once_with(
        "https://api.cloudflare.com/client/v4/accounts/acc-123/ai/run/@cf/black-forest-labs/flux-2-klein-4b",
        headers={"Authorization": "Bearer tok-456"},
        files={
            "prompt": (None, "a cyberpunk lizard"),
            "width": (None, "512"),
            "height": (None, "512"),
        },
    )

    # Also verify raw bytes response (e.g. SDXL-Lightning) enforces 512x512
    png_bytes = _make_test_image(512, 512, "PNG")
    png_resp = MagicMock()
    png_resp.status_code = 200
    png_resp.headers = {"content-type": "image/png"}
    png_resp.content = png_bytes
    mock_client.post = AsyncMock(return_value=png_resp)
    with patch("app.core.services.image_gen.httpx.AsyncClient", return_value=mock_client):
        png_res = asyncio.run(svc.generate_image("a shadow", model="@cf/bytedance/stable-diffusion-xl-lightning"))
    assert png_res.data == png_bytes
    assert png_res.content_type == "image/png"
    mock_client.post.assert_awaited_once_with(
        "https://api.cloudflare.com/client/v4/accounts/acc-123/ai/run/@cf/bytedance/stable-diffusion-xl-lightning",
        headers={"Authorization": "Bearer tok-456"},
        json={"prompt": "a shadow", "num_steps": 4, "width": 512, "height": 512},
    )


def test_image_gen_resizes_non_512_outputs() -> None:
    # Square 1024x1024 -> scaled down to 512x512
    sq_bytes = _make_test_image(1024, 1024, "JPEG")
    out_sq, out_sq_mime = ImageGenService._ensure_output_dimensions(sq_bytes, "image/jpeg")
    assert out_sq_mime == "image/jpeg"
    with Image.open(io.BytesIO(out_sq)) as im:
        assert im.size == (512, 512)

    # Non-square 800x600 -> fitted to 512x512
    rect_bytes = _make_test_image(800, 600, "PNG")
    out_rect, out_rect_mime = ImageGenService._ensure_output_dimensions(rect_bytes, "image/png")
    assert out_rect_mime == "image/png"
    with Image.open(io.BytesIO(out_rect)) as im:
        assert im.size == (512, 512)

    # Non-512 reference image passed to FLUX.2 multipart builder -> normalized to 512x512
    big_ref = _make_test_image(1024, 768, "PNG")
    files = ImageGenService._build_flux2_multipart(
        "test",
        steps=4,
        model_name="@cf/black-forest-labs/flux-2-dev",
        width=512,
        height=512,
        reference_images=[big_ref],
    )
    _, norm_bytes, norm_mime = files["input_image_0"]
    assert norm_mime == "image/png"
    assert isinstance(norm_bytes, bytes)
    with Image.open(io.BytesIO(norm_bytes)) as im:
        assert im.size == (512, 512)


def test_credit_ledger_balance_and_spend() -> None:
    from uuid import uuid4

    from app.core.models.credit import CreditLedger
    from app.core.services.credits import (
        InsufficientCreditsError,
        get_user_credit_balance,
        record_credit_entry,
        spend_credits,
    )

    uid = uuid4()
    rows: list[CreditLedger] = []

    class FakeSession:
        def add(self, obj: CreditLedger) -> None:
            rows.append(obj)

        async def flush(self) -> None:
            return None

        async def exec(self, stmt: object) -> SimpleNamespace:
            total = sum(r.amount for r in rows if r.user_id == uid)
            return SimpleNamespace(one=lambda: total)

    session = FakeSession()
    assert asyncio.run(get_user_credit_balance(session, uid)) == 0  # type: ignore[arg-type]

    asyncio.run(
        record_credit_entry(
            session,  # type: ignore[arg-type]
            user_id=uid,
            amount=100,
            transaction_type="grant",
            reason="signup_bonus",
        )
    )
    assert asyncio.run(get_user_credit_balance(session, uid)) == 100  # type: ignore[arg-type]

    spent = asyncio.run(
        spend_credits(
            session,  # type: ignore[arg-type]
            user_id=uid,
            amount=35,
            reason="comic_page_render",
        )
    )
    assert spent.amount == -35
    assert spent.transaction_type == "spend"
    assert asyncio.run(get_user_credit_balance(session, uid)) == 65  # type: ignore[arg-type]

    with pytest.raises(InsufficientCreditsError):
        asyncio.run(spend_credits(session, user_id=uid, amount=70))  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="non-zero"):
        asyncio.run(record_credit_entry(session, user_id=uid, amount=0))  # type: ignore[arg-type]


def test_story_character_tools_get_update_delete() -> None:
    import json
    from uuid import uuid4

    from app.core.models.character import Character
    from app.core.models.story import Story
    from app.features.stories.tools import build_story_tools

    story = Story(owner_id=uuid4(), title="Test", initial_idea="Idea")
    chars: list[Character] = []

    class FakeExecResult:
        def __init__(self, items: list[Character]) -> None:
            self._items = items

        def first(self) -> Character | None:
            return self._items[0] if self._items else None

        def all(self) -> list[Character]:
            return list(self._items)

    class FakeSession:
        def add(self, obj: object) -> None:
            if isinstance(obj, Character) and obj not in chars:
                chars.append(obj)

        async def flush(self) -> None:
            return None

        async def delete(self, obj: object) -> None:
            if isinstance(obj, Character) and obj in chars:
                chars.remove(obj)

        async def get(self, model: type[object], key: object) -> object | None:
            if model is Character:
                return next((c for c in chars if c.id == key), None)
            return None

        async def exec(self, stmt: object) -> FakeExecResult:
            entity = stmt.column_descriptions[0]["entity"]  # type: ignore[attr-defined]
            if entity is not Character:
                return FakeExecResult([])
            items = [c for c in chars if c.story_id == story.id]
            for criterion in getattr(stmt, "_where_criteria", ()):
                left = getattr(criterion, "left", None)
                right = getattr(criterion, "right", None)
                if getattr(left, "key", None) == "name" and hasattr(right, "value"):
                    items = [c for c in items if c.name == right.value]
            return FakeExecResult(items)

    tools = {t.name: t for t in build_story_tools(FakeSession(), story)}  # type: ignore[arg-type]

    # Create via upsert_character
    created = json.loads(
        asyncio.run(tools["upsert_character"].ainvoke({"name": "Aria", "role": "protagonist"}))
    )
    char_id = created["character_id"]
    assert f"id:{char_id}" in created["compressed_summary"]

    # Fetch via get_character
    fetched = json.loads(asyncio.run(tools["get_character"].ainvoke({"character_id": char_id})))
    assert fetched["found"] is True
    assert fetched["name"] == "Aria"

    # Update via update_character
    updated = json.loads(
        asyncio.run(
            tools["update_character"].ainvoke(
                {
                    "character_id": char_id,
                    "new_name": "Aria Vance",
                    "short_description": "Sky pilot",
                }
            )
        )
    )
    assert updated["name"] == "Aria Vance"
    assert f"id:{char_id}" in updated["compressed_summary"]

    # Delete via delete_character
    deleted = json.loads(asyncio.run(tools["delete_character"].ainvoke({"character_id": char_id})))
    assert deleted == {"deleted": True, "character_id": char_id, "name": "Aria Vance"}
    assert chars == []


def test_agent_history_capped_to_max_messages() -> None:
    from uuid import uuid4

    from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

    from app.core.models.discovery import ConversationMessage, StoryConversation
    from app.core.models.enums import ConversationRole
    from app.core.models.story import Story
    from app.features.stories.agent import MAX_MESSAGES, run_story_ai_chat

    story = Story(owner_id=uuid4(), title="Cap Test", initial_idea="Test")
    conv = StoryConversation(story_id=story.id, conversation_type="story_ai")
    history_rows = [
        ConversationMessage(
            conversation_id=conv.id,
            role=ConversationRole.USER if i % 2 == 1 else ConversationRole.ASSISTANT,
            content=f"msg-{i}",
            sequence_number=i,
        )
        for i in range(1, 36)
    ]
    seen_batches: list[list[object]] = []

    class FakeExecResult:
        def __init__(self, items: list[object]) -> None:
            self._items = items

        def first(self) -> object | None:
            return self._items[0] if self._items else None

        def all(self) -> list[object]:
            return list(self._items)

    class FakeSession:
        def add(self, obj: object) -> None:
            if isinstance(obj, ConversationMessage):
                history_rows.append(obj)

        async def flush(self) -> None:
            return None

        async def commit(self) -> None:
            return None

        async def refresh(self, obj: object) -> None:
            return None

        async def exec(self, stmt: object) -> FakeExecResult:
            entity = stmt.column_descriptions[0]["entity"]  # type: ignore[attr-defined]
            if entity is StoryConversation:
                return FakeExecResult([conv])
            if entity is ConversationMessage:
                return FakeExecResult(history_rows)
            return FakeExecResult([])

    class FakeBoundLLM:
        async def ainvoke(self, messages: list[object]) -> AIMessage:
            seen_batches.append(list(messages))
            return AIMessage(content="Done")

    class FakeLLMService:
        def bind_tools(self, tools: object, **kwargs: object) -> FakeBoundLLM:
            return FakeBoundLLM()

    res = asyncio.run(
        run_story_ai_chat(
            session=FakeSession(),  # type: ignore[arg-type]
            llm_service=FakeLLMService(),  # type: ignore[arg-type]
            story=story,
            user_message="latest-user-msg",
        )
    )
    assert res.reply == "Done"
    sent = seen_batches[0]
    assert isinstance(sent[0], SystemMessage)
    assert isinstance(sent[-1], HumanMessage)
    assert sent[-1].content == "latest-user-msg"
    history_sent = sent[1:-1]
    assert len(history_sent) == MAX_MESSAGES == 25
    assert [m.content for m in history_sent] == [f"msg-{i}" for i in range(11, 36)]
    assert history_rows[-2].sequence_number == 36
    assert history_rows[-1].sequence_number == 37


def test_storage_service_upload_and_presign() -> None:
    svc_no_creds = StorageService(_cf_settings(r2_access_key_id="", r2_bucket_name=""))
    with pytest.raises(StorageError, match="not configured"):
        asyncio.run(svc_no_creds.upload_bytes(b"abc", key="test/a.jpg"))

    mock_r2 = MagicMock()
    mock_r2.__aenter__ = AsyncMock(return_value=mock_r2)
    mock_r2.__aexit__ = AsyncMock(return_value=None)
    mock_r2.put_object = AsyncMock(return_value={})
    mock_r2.generate_presigned_url = AsyncMock(return_value="https://signed.example/a.jpg")
    mock_r2.delete_object = AsyncMock(return_value={})

    mock_session = MagicMock()
    mock_session.client.return_value = mock_r2

    svc = StorageService(_cf_settings())
    with patch("app.core.services.storage.aioboto3.Session", return_value=mock_session):
        uploaded = asyncio.run(
            svc.upload_generated_image(b"jpeg-bytes", prefix="panels/123", extension="jpg")
        )
        assert uploaded.bucket == "storylua-test"
        assert uploaded.key.startswith("panels/123/")
        assert uploaded.key.endswith(".jpg")
        assert uploaded.size_bytes == len(b"jpeg-bytes")
        assert uploaded.public_url == f"https://pub-test.r2.dev/{uploaded.key}"

        signed = asyncio.run(svc.get_presigned_url(uploaded.key, expires_in=600))
        assert signed == "https://signed.example/a.jpg"

        asyncio.run(svc.delete_object(uploaded.key))
        mock_r2.delete_object.assert_awaited_once_with(
            Bucket="storylua-test", Key=uploaded.key
        )


def test_llm_service_validation_and_generation() -> None:
    from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

    class ConceptStub(BaseModel):
        title: str
        genre: list[str]

    svc_no_key = LLMService(_cf_settings(google_api_key=""))
    with pytest.raises(LLMError, match="not configured"):
        asyncio.run(svc_no_key.generate("Tell me a story", ConceptStub))

    svc = LLMService(_cf_settings(google_api_key="gem-key", gemini_model="gemini-3.5-flash-lite"))
    with pytest.raises(ValueError, match="Prompt must not be empty"):
        asyncio.run(svc.generate("   ", ConceptStub))
    with pytest.raises(ValueError, match="temperature must be between"):
        asyncio.run(svc.generate("Hello", ConceptStub, temperature=2.5))
    with pytest.raises(ValueError, match="Unsupported history message role"):
        asyncio.run(svc.generate("Hello", ConceptStub, history=[("alien", "hi")]))

    assert not hasattr(svc, "generate_text")

    mock_llm = MagicMock()
    structured_runnable = MagicMock()
    structured_runnable.ainvoke = AsyncMock(
        return_value=ConceptStub(title="The Shadow Within", genre=["dark fantasy"])
    )
    mock_llm.with_structured_output.return_value = structured_runnable

    history = [
        ("user", "I want a story about a boy whose shadow is alive."),
        {"role": "assistant", "content": "What genre are you imagining?"},
        HumanMessage(content="Dark fantasy"),
    ]

    with patch("app.core.services.llm.ChatGoogleGenerativeAI", return_value=mock_llm):
        concept = asyncio.run(
            svc.generate(
                "Generate the concept",
                ConceptStub,
                system_prompt="You are a story assistant.",
                history=history,
            )
        )
        assert concept.title == "The Shadow Within"
        assert concept.genre == ["dark fantasy"]

    sent_messages = structured_runnable.ainvoke.await_args.args[0]
    assert isinstance(sent_messages[0], SystemMessage)
    assert isinstance(sent_messages[1], HumanMessage)
    assert isinstance(sent_messages[2], AIMessage)
    assert isinstance(sent_messages[3], HumanMessage)
    assert isinstance(sent_messages[4], HumanMessage)
    assert sent_messages[4].content == "Generate the concept"

